"""Offline delivery evidence and optional experiments in the named local course cluster.

Offline success is not a cluster, registry, hosted CI, Gateway or GitOps-controller test.
"""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile,time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/39-44-delivery'
HELM=str(ROOT/'.local/bin/helm') if (ROOT/'.local/bin/helm').exists() else shutil.which('helm')
BASE=['kubectl','--kubeconfig',str(ROOT/'labs/07-local-cluster/.state/kubeconfig'),'--context','kind-k8s-visual-lab']
def run(args,check=True):return subprocess.run(args,cwd=ROOT,text=True,capture_output=True,check=check,timeout=180)
def k(*args):return run(BASE+list(args)).stdout

def promotion(stable,candidate):
    """Original course policy, not a Kubernetes or Gateway controller algorithm."""
    if any(x.get('samples',0)<100 or x.get('fresh') is not True for x in [stable,candidate]):return 'hold'
    if candidate['errors']/candidate['samples']>0.02:return 'abort'
    if candidate['errors']/candidate['samples']-stable['errors']/stable['samples']>0.01:return 'abort'
    return 'eligible-for-review'

def offline():
    assert HELM,'Install Helm and put it on PATH, or use .local/bin/helm.'
    version=run([HELM,'version','--short']).stdout.strip()
    chart=str(LAB/'chart')
    lint=run([HELM,'lint',chart,'--strict']);assert '0 chart(s) failed' in lint.stdout
    def render(*flags):return list(yaml.safe_load_all(run([HELM,'template','course',chart,'--namespace','delivery-lab',*flags]).stdout))
    a=render();b=render('-f',str(LAB/'values-green.yaml'))
    dep=lambda docs:next(e for e in docs if e['kind']=='Deployment')
    svc=lambda docs:next(e for e in docs if e['kind']=='Service')
    da,db=dep(a),dep(b)
    assert da['spec']['replicas']==1 and db['spec']['replicas']==2
    assert da['spec']['selector']==db['spec']['selector']
    assert svc(a)['spec']['selector']==da['spec']['template']['metadata']['labels']
    assert da['spec']['template']['spec']['containers'][0]['env'][0]['value']=='teaching-a'
    assert db['spec']['template']['spec']['containers'][0]['env'][0]['value']=='teaching-b'
    invalid=run([HELM,'template','course',chart,'-f',str(LAB/'values-invalid.yaml')],check=False)
    assert invalid.returncode!=0 and 'replicaCount' in invalid.stderr
    synthetic_digest='sha256:'+'a'*64
    pinned=dep(render('--set-string','image.digest='+synthetic_digest))
    assert pinned['spec']['template']['spec']['containers'][0]['image'].endswith('@'+synthetic_digest)
    docs=list(yaml.safe_load_all((LAB/'canary.yaml').read_text()))
    deployments=[d for d in docs if d['kind']=='Deployment']
    services=[d for d in docs if d['kind']=='Service']
    def membership(selector):
        return {d['metadata']['name'] for d in deployments if all(d['spec']['template']['metadata']['labels'].get(a)==b for a,b in selector.items())}
    assert membership(next(s for s in services if s['metadata']['name']=='web-shared')['spec']['selector'])=={'web-stable','web-canary'}
    assert membership(next(s for s in services if s['metadata']['name']=='web-canary')['spec']['selector'])=={'web-canary'}
    stable=dict(samples=1000,errors=5,fresh=True)
    outcomes={'too_little_evidence':promotion(stable,dict(samples=20,errors=0,fresh=True)),
      'missing_evidence':promotion(stable,dict(samples=1000,errors=0,fresh=False)),
      'candidate_regression':promotion(stable,dict(samples=1000,errors=50,fresh=True)),
      'candidate_within_policy':promotion(stable,dict(samples=1000,errors=5,fresh=True))}
    assert list(outcomes.values())==['hold','hold','abort','eligible-for-review']
    # Synthetic artifact records test equality gates, not image provenance.
    artifact={'sourceCommit':'b'*40,'imageDigest':synthetic_digest,'testsPassed':True}
    promoted=dict(artifact);changed=dict(artifact,imageDigest='sha256:'+'c'*64)
    def identity_gate(tested,proposed):return tested['testsPassed'] and tested['sourceCommit']==proposed['sourceCommit'] and tested['imageDigest']==proposed['imageDigest']
    assert identity_gate(artifact,promoted) and not identity_gate(artifact,changed)
    desired={'image':'approved-a','replicas':1};drift={'image':'manual-b','replicas':3}
    differing=sorted(k for k in desired if desired[k]!=drift.get(k))
    manual_only=dict(drift);reconciled=dict(drift);reconciled.update(desired)
    assert manual_only!=desired and reconciled==desired and differing==['image','replicas']
    yaml_files=0
    for p in LAB.glob('*.yaml'):list(yaml.safe_load_all(p.read_text()));yaml_files+=1
    return dict(helm_version=version,helm_lint_passed=True,values_overrides_rendered=True,selectors_stable=True,
      negative_replicas_rejected=True,digest_template_rendered=True,digest_is_synthetic_not_registry_verified=True,
      selector_membership_model_passed=True,canary_policy_model=outcomes,artifact_identity_mismatch_rejected=True,
      drift_model_fields=differing,drift_model_is_not_a_controller_test=True,example_yaml_files_parsed=yaml_files)

def cluster():
    nodes=json.loads(k('get','nodes','-o','json'))['items']
    assert len(nodes)==1 and nodes[0]['metadata']['name']=='k8s-visual-lab-control-plane'
    run(['sh',str(LAB/'prepare.sh')])
    def request(service):
        raw=k('-n','delivery-lab','exec','delivery-client','--','wget','-qO-','-T','5','http://'+service+'.delivery-lab.svc/')
        return json.loads(raw)['release']
    assert request('web-stable')=='stable' and request('web-canary')=='canary'
    for _ in range(12):assert request('web-shared') in ['stable','canary']
    assert request('web-active')=='blue' and request('web-preview')=='green'
    k('-n','delivery-lab','patch','service','web-active','--type=merge','-p','{"spec":{"selector":{"app":"bg-web","release":"green"}}}')
    try:
        stop=time.monotonic()+25
        while True:
            try:
                if request('web-active')=='green':break
            except (subprocess.CalledProcessError,json.JSONDecodeError):
                pass
            if time.monotonic()>stop:raise AssertionError('Cutover did not propagate')
            time.sleep(.3)
    finally:
        k('-n','delivery-lab','patch','service','web-active','--type=merge','-p','{"spec":{"selector":{"app":"bg-web","release":"blue"}}}')
    return dict(canary_direct_paths_passed=True,shared_selector_requests_passed=True,blue_green_cutover_observed=True,
                active_selector_restored_to_blue=True,weighted_gateway_tested=False,existing_connection_cutover_tested=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--cluster',action='store_true');args=parser.parse_args()
    report={'verified_on':datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),'offline':offline(),
      'cluster':{'run':False,'reason':'Not requested; pass --cluster to run the optional named-cluster experiments'},
      'not_tested':['image build or registry push','Gateway traffic weighting','Helm install/upgrade/rollback in a cluster','hosted CI workflow','Argo CD installation, sync, self-heal or pruning']}
    if args.cluster:report['cluster']={'run':True,**cluster()}
    else:print('Offline only: no cluster resources changed.')
    (LAB/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
