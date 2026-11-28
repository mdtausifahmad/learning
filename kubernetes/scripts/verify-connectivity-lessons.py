"""Verify Concepts 13-19 only in the explicitly targeted local learning cluster.
No real credentials are used; public dummy values are compared without printing them.
Run from any directory after Lesson 07. A full run prepares this batch's fixtures.
--resume reuses recorded networking results, then repeats later observations.
"""
import json
import sys
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/13-19-connectivity'
BASE = ['kubectl', '--kubeconfig', str(ROOT/'labs/07-local-cluster/.state/kubeconfig'),
        '--context', 'kind-k8s-visual-lab']
OUT = {}


def k(*args):
    result=subprocess.run(BASE+list(args), text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def obj(kind, name=None, ns='connectivity-lab', extra=()):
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


def save(section):
    (LAB/'verification.json').write_text(json.dumps(OUT,indent=2)+'\n')
    print(section+' checked.',flush=True)


def pod_for(app):
    return next(p for p in obj('pods',extra=('-l','app='+app))['items']
                if not p['metadata'].get('deletionTimestamp') and ready(p))


def endpoint_ips(service='web'):
    return sorted(e['addresses'][0] for s in obj('endpointslices',extra=('-l','kubernetes.io/service-name='+service))['items']
                  for e in s.get('endpoints',[]) if e.get('conditions',{}).get('ready'))


def endpoint_uids(service='web'):
    return {e.get('targetRef', {}).get('uid')
            for s in obj('endpointslices', extra=('-l', 'kubernetes.io/service-name='+service))['items']
            for e in s.get('endpoints', [])}


def fetch(client,url,ns='connectivity-lab'):
    p=subprocess.run(BASE+['-n',ns,'exec',client,'--','wget','-qO-','-T','2',url],text=True,capture_output=True,timeout=8)
    return p.stdout.strip() if p.returncode==0 else False


if '--resume' in sys.argv:
    OUT=json.loads((LAB/'verification.json').read_text())
else:
    k('apply', '-f', str(LAB/'namespaces.yaml'))
    k('apply', '-f', str(LAB/'web.yaml'), '-f', str(LAB/'clients.yaml'))
    k('delete', '-f', str(LAB/'deny-web-ingress.yaml'),
      '-f', str(LAB/'allow-labeled-client.yaml'), '--ignore-not-found')
    for name in ['web']:
        k('-n','connectivity-lab','rollout','status','deployment/'+name,'--timeout=120s')
    for name in ['client-allowed','client-other']:
        k('-n','connectivity-lab','wait','--for=condition=Ready','pod/'+name,'--timeout=120s')
    k('-n','connectivity-peer','wait','--for=condition=Ready','pod/client-peer','--timeout=120s')
    pods=obj('pods',extra=('-l','app=net-web'))['items'];ips=sorted(p['status']['podIP'] for p in pods)
    assert len(ips)==2
    for ip in ips:
        assert wait_for(lambda: fetch('client-allowed','http://'+ip+':8080/hostname')).startswith('web-')
    OUT['pod_networking']=dict(direct_pod_http=True,pod_ips=ips,nodes=sorted({p['spec']['nodeName'] for p in pods}),cross_node_tested=False)
    svc=obj('service','web');vip=svc['spec']['clusterIP']
    assert wait_for(lambda: endpoint_ips()==ips)
    assert wait_for(lambda: fetch('client-allowed','http://'+vip+'/hostname')).startswith('web-')
    old=pods[0]
    k('-n','connectivity-lab','delete','pod',old['metadata']['name'],'--wait=true')
    k('-n','connectivity-lab','rollout','status','deployment/web','--timeout=120s')
    # IPAM may reuse an address. Object UID proves the removed Pod left discovery.
    wait_for(lambda: len(endpoint_ips())==2 and old['metadata']['uid'] not in endpoint_uids())
    assert obj('service','web')['spec']['clusterIP']==vip
    OUT['services']=dict(cluster_ip=vip,service_ip_preserved_after_pod_replacement=True,
        old_pod_uid=old['metadata']['uid'],ready_endpoint_ips=endpoint_ips(),backend_port=8080,service_port=80)
    save('Pod networking and Service replacement')

vip=OUT['services']['cluster_ip']

dns_a=k('-n','connectivity-lab','exec','client-allowed','--','nslookup','-type=A','web.connectivity-lab.svc.cluster.local.')
assert vip in dns_a
headless=k('-n','connectivity-lab','exec','client-allowed','--','nslookup','-type=A','web-headless.connectivity-lab.svc.cluster.local.')
assert all(ip in headless for ip in endpoint_ips())
assert wait_for(lambda: fetch('client-peer','http://web.connectivity-lab.svc/hostname',ns='connectivity-peer')).startswith('web-')
OUT['dns']=dict(normal_service_answers_cluster_ip=True,headless_answers_ready_pod_ips=True,cross_namespace_qualified_http=True)
OUT['external_traffic']=dict(gateway_api_available=bool(k('api-resources','--api-group=gateway.networking.k8s.io','-o','name')),
    ingress_server_dry_run_accepted='dry run' in k('apply','--dry-run=server','-f',str(LAB/'ingress-example.yaml')),
    external_controller_route_tested=False)
save('DNS and external-API prerequisites')

url='http://'+endpoint_ips()[0]+':8080/hostname'
assert fetch('client-other',url)
try:
    k('apply','-f',str(LAB/'deny-web-ingress.yaml'))
    stop=time.monotonic()+15;blocked=False
    while time.monotonic()<stop:
        if not fetch('client-other',url):blocked=True;break
        time.sleep(1)
    k('apply','-f',str(LAB/'allow-labeled-client.yaml'))
    if blocked:
        wait_for(lambda: fetch('client-allowed',url),timeout=30)
        assert not fetch('client-other',url)
        assert not fetch('client-peer',url,ns='connectivity-peer')
    OUT['network_policy']=dict(api_accepted=True,deny_blocked_tested_pod_flow=blocked,
        allow_peer_semantics_traffic_verified=blocked,
        conclusion='enforcement observed' if blocked else 'API acceptance did not enforce the tested deny rule in this environment')
finally:
    k('delete','-f',str(LAB/'deny-web-ingress.yaml'),'-f',str(LAB/'allow-labeled-client.yaml'),'--ignore-not-found')
save('NetworkPolicy enforcement boundary')

# Reset only the dedicated public teaching fixtures for repeatable comparisons.
k('apply', '-f', str(LAB/'configmap.yaml'), '-f', str(LAB/'config-reader.yaml'))
k('-n', 'connectivity-lab', 'rollout', 'restart', 'deployment/config-reader')
k('-n', 'connectivity-lab', 'rollout', 'status', 'deployment/config-reader', '--timeout=120s')
config=pod_for('config-reader');name=config['metadata']['name']
initial=k('-n','connectivity-lab','exec',name,'--','printenv','APP_MODE')
assert initial=='blue'
k('-n','connectivity-lab','patch','configmap/app-settings','--type=merge','-p','{"data":{"mode":"green"}}')
wait_for(lambda: k('-n','connectivity-lab','exec',name,'--','cat','/etc/course-config/mode')=='green',timeout=180)
assert k('-n','connectivity-lab','exec',name,'--','printenv','APP_MODE')=='blue'
assert k('-n','connectivity-lab','exec',name,'--','cat','/etc/pinned-mode')=='blue'
assert obj('pod',name)['metadata']['uid']==config['metadata']['uid']
k('-n','connectivity-lab','rollout','restart','deployment/config-reader')
k('-n','connectivity-lab','rollout','status','deployment/config-reader','--timeout=120s')
new_config=pod_for('config-reader')
assert k('-n','connectivity-lab','exec',new_config['metadata']['name'],'--','printenv','APP_MODE')=='green'
OUT['configmaps']=dict(projected_file_updated=True,environment_stayed_old=True,subpath_stayed_old=True,
    projection_did_not_replace_pod=True,new_pod_uid_after_explicit_rollout=new_config['metadata']['uid']!=config['metadata']['uid'],new_environment_loaded=True)
save('ConfigMap update paths')

import base64
dummy1='demo-token-v1-NOT-A-REAL-CREDENTIAL';dummy2='demo-token-v2-NOT-A-REAL-CREDENTIAL'
k('apply', '-f', str(LAB/'secret.yaml'), '-f', str(LAB/'secret-reader.yaml'))
k('-n', 'connectivity-lab', 'rollout', 'restart', 'deployment/secret-reader')
k('-n', 'connectivity-lab', 'rollout', 'status', 'deployment/secret-reader', '--timeout=120s')
secret=obj('secret','demo-auth')
assert base64.b64decode(secret['data']['token']).decode()==dummy1,'Only the public dummy fixture may be used'
reader=pod_for('secret-reader');name=reader['metadata']['name']
assert k('-n','connectivity-lab','exec',name,'--','printenv','DEMO_TOKEN')==dummy1
k('-n','connectivity-lab','patch','secret/demo-auth','--type=merge','-p',json.dumps({'stringData':{'token':dummy2}}))
wait_for(lambda: k('-n','connectivity-lab','exec',name,'--','cat','/etc/course-auth/token')==dummy2,timeout=180)
assert k('-n','connectivity-lab','exec',name,'--','printenv','DEMO_TOKEN')==dummy1
assert k('-n','connectivity-lab','exec',name,'--','cat','/etc/pinned-token')==dummy1
k('-n','connectivity-lab','rollout','restart','deployment/secret-reader')
k('-n','connectivity-lab','rollout','status','deployment/secret-reader','--timeout=120s')
new_reader=pod_for('secret-reader')
assert k('-n','connectivity-lab','exec',new_reader['metadata']['name'],'--','printenv','DEMO_TOKEN')==dummy2
OUT['secrets']=dict(only_public_dummy_fixture_used=True,data_base64_readback_verified=True,stringData_returned='stringData' in secret,
    projected_file_updated=True,environment_stayed_old=True,subpath_stayed_old=True,explicit_rollout_loaded_new_environment=True,
    secret_values_recorded=False,encryption_at_rest_verified=False)
OUT['prior_course']=dict(learn_web_ready=obj('deployment','web',ns='learn')['status']['readyReplicas'],
    visual_dev_web_ready=obj('deployment','web',ns='visual-dev')['status']['readyReplicas'])
save('Secret delivery and previous workloads')
print(json.dumps(OUT,indent=2),flush=True)


