"""Run Concepts 08-12 checks only against the dedicated local learning cluster.

Requires the prepared manifests to be applied. It restores probe readiness,
leaves revision B at two replicas, and removes the deliberate crash-loop Pod.
"""
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/08-12-application'
BASE = ['kubectl', '--kubeconfig', str(ROOT/'labs/07-local-cluster/.state/kubeconfig'),
        '--context', 'kind-k8s-visual-lab']
OUT = {}


def k(*args):
    result=subprocess.run(BASE+list(args), text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def obj(kind, name=None, ns='visual-dev', extra=()):
    args = ['-n', ns, 'get', kind]
    if name:
        args.append(name)
    return json.loads(k(*args, *extra, '-o', 'json'))


def wait_for(fn, timeout=60):
    stop = time.monotonic()+timeout
    while time.monotonic()<stop:
        value=fn()
        if value:
            return value
        time.sleep(0.5)
    raise AssertionError('Timed out waiting for lab observation')


def ready(p):
    return any(c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions',[]))


def endpoint_ready():
    slices = obj('endpointslices', extra=('-l','kubernetes.io/service-name=probe-demo'))
    return [e.get('conditions',{}).get('ready') for s in slices['items'] for e in s.get('endpoints',[])]


def rs_set():
    return {x['metadata']['uid'] for x in obj('replicasets',extra=('-l','app=web'))['items']}


k('apply','-f',str(LAB/'web-dev.yaml'))
for ns in ['visual-dev','visual-prod']:
    k('-n',ns,'rollout','status','deployment/web','--timeout=120s')
dev, prod = obj('deployment','web'),obj('deployment','web',ns='visual-prod')
assert dev['metadata']['uid']!=prod['metadata']['uid']
nodes = sorted({p['spec']['nodeName'] for ns in ['visual-dev','visual-prod']
                for p in obj('pods',ns=ns,extra=('-l','app=web'))['items']})
OUT['namespaces'] = dict(dev_uid=dev['metadata']['uid'],prod_uid=prod['metadata']['uid'],nodes=nodes)

queries={
    'app=selector-sample,environment in (dev,staging)':['sample-a','sample-b'],
    'app=selector-sample,environment!=dev':['sample-b','sample-c'],
    'app=selector-sample,environment,environment!=dev':['sample-b'],
}
OUT['selectors']={}
for q, expected in queries.items():
    names=sorted(p['metadata']['name'] for p in obj('pods',extra=('-l',q))['items'])
    assert names==expected,(q,names)
    OUT['selectors'][q]=names
old=rs_set()
old_active={x['metadata']['uid'] for x in obj('replicasets',extra=('-l','app=web'))['items'] if x['spec']['replicas']>0}
k('-n','visual-dev','label','deployment/web','learning.example.com/reviewed=true','--overwrite')
assert rs_set()==old
OUT['selectors']['deployment_metadata_label_created_revision']=False
print('Namespaces and selector checks passed.',flush=True)

k('-n','visual-dev','scale','deployment/web','--replicas=3')
k('-n','visual-dev','rollout','status','deployment/web','--timeout=120s')
assert rs_set()==old
pod=obj('pods',extra=('-l','app=web'))['items'][0]
rs_name=pod['metadata']['ownerReferences'][0]['name']
rs_owner=obj('replicaset',rs_name)['metadata']['ownerReferences'][0]
assert rs_owner['kind']=='Deployment' and rs_owner['uid']==dev['metadata']['uid']
k('apply','-f',str(LAB/'web-dev-revision-b.yaml'))
k('-n','visual-dev','rollout','status','deployment/web','--timeout=120s')
rs_summary=[dict(name=x['metadata']['name'],uid=x['metadata']['uid'],target=x['spec']['replicas'])
            for x in obj('replicasets',extra=('-l','app=web'))['items']]
assert sorted(x['target'] for x in rs_summary)==[0,2]
new_active={x['uid'] for x in rs_summary if x['target']>0}
assert not (new_active & old_active)
OUT['deployments']=dict(scale_created_revision=False,template_change_activated_different_replicaset=True,
                       created_new_replicaset_uid=bool(rs_set()-old),replicasets=rs_summary)
print('Deployment, ReplicaSet and owner-reference checks passed.',flush=True)

wait_for(lambda: obj('pod','success-demo')['status']['phase']=='Succeeded')
wait_for(lambda: obj('pod','failure-demo')['status']['phase']=='Failed')
crash=wait_for(lambda: (p if p['status'].get('containerStatuses',[{}])[0].get('state',{}).get('waiting',{}).get('reason')=='CrashLoopBackOff' else False)
               if (p:=obj('pod','restart-demo')) else False)
OUT['lifecycle']=dict(success_phase=obj('pod','success-demo')['status']['phase'],
    failure_exit=obj('pod','failure-demo')['status']['containerStatuses'][0]['state']['terminated']['exitCode'],
    crash_phase=crash['status']['phase'],crash_reason=crash['status']['containerStatuses'][0]['state']['waiting']['reason'],
    crash_restart_count=crash['status']['containerStatuses'][0]['restartCount'])
print('Terminal phases and container backoff checks passed.',flush=True)

k('-n','visual-dev','wait','--for=condition=Ready','pod/probe-demo','--timeout=120s')
p=obj('pod','probe-demo');uid=p['metadata']['uid'];count=p['status']['containerStatuses'][0]['restartCount']
assert p['status']['containerStatuses'][0]['started'] is True
wait_for(lambda: endpoint_ready()==[True])
k('-n','visual-dev','exec','probe-demo','-c','web','--','rm','/tmp/ready')
k('-n','visual-dev','wait','--for=condition=Ready=false','pod/probe-demo','--timeout=30s')
wait_for(lambda: endpoint_ready()==[False])
unready=obj('pod','probe-demo')
assert unready['status']['phase']=='Running'
assert unready['status']['containerStatuses'][0]['restartCount']==count
OUT['readiness']=dict(phase=unready['status']['phase'],ready=ready(unready),
                     endpoint_ready=endpoint_ready(),restart_count_unchanged=True)
k('-n','visual-dev','exec','probe-demo','-c','web','--','touch','/tmp/ready')
k('-n','visual-dev','wait','--for=condition=Ready','pod/probe-demo','--timeout=30s')
wait_for(lambda: endpoint_ready()==[True])
k('-n','visual-dev','exec','probe-demo','-c','web','--','rm','/tmp/live')
wait_for(lambda: obj('pod','probe-demo')['status']['containerStatuses'][0]['restartCount']>count)
k('-n','visual-dev','wait','--for=condition=Ready','pod/probe-demo','--timeout=60s')
wait_for(lambda: endpoint_ready()==[True])
after=obj('pod','probe-demo');assert after['metadata']['uid']==uid
def service_reply():
    # Endpoint readiness and dataplane programming are asynchronous observations.
    p=subprocess.run(BASE+['-n','visual-dev','exec','probe-demo','-c','web','--','wget','-qO-','-T','2',
                           'http://probe-demo.visual-dev.svc'],capture_output=True,text=True,timeout=8)
    return p.stdout.strip() if p.returncode==0 else False

reply=wait_for(service_reply,timeout=30)
assert reply=='probe lab is serving',reply
OUT['liveness']=dict(same_pod_uid=True,pod_uid=uid,restarts_before=count,
    restarts_after=after['status']['containerStatuses'][0]['restartCount'],ready=ready(after),service_http_reply=reply)
k('-n','visual-dev','delete','pod','restart-demo','--wait=true')
OUT['cleanup']=dict(deliberate_crash_pod_deleted=True,prior_learn_web_ready=obj('deployment','web',ns='learn')['status']['readyReplicas'])
(LAB/'verification.json').write_text(json.dumps(OUT,indent=2)+'\n')
print(json.dumps(OUT,indent=2),flush=True)
