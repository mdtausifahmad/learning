"""Observe Lessons 30-38 in the explicit single-node local course cluster.

Uses public fixtures in operations-lab. No Node drain, cloud provisioning,
metrics-stack installation, or real alert notification is performed.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import time
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/30-38-operations'
NS='operations-lab'
BASE=['kubectl','--kubeconfig',str(ROOT/'labs/07-local-cluster/.state/kubeconfig'),
      '--context','kind-k8s-visual-lab']
RECORD=LAB/'verification.json'
OUT=json.loads(RECORD.read_text()) if RECORD.exists() else {}


def command(*args, data=None, check=True):
    p=subprocess.run(BASE+list(args),input=data,text=True,capture_output=True,timeout=190)
    if check and p.returncode:
        raise RuntimeError(' '.join(args[:4])+': '+p.stderr.strip())
    return p


def k(*args, **kwargs):
    return command(*args,**kwargs).stdout.strip()


def get(kind,name=None,ns=NS,selector=None,missing=False):
    args=(['-n',ns] if ns else [])+['get',kind]+([name] if name else [])
    if selector:args+=['-l',selector]
    if missing:args+=['--ignore-not-found']
    raw=k(*args,'-o','json')
    return json.loads(raw) if raw else None


def apply(*names):
    args=['apply']
    for name in names:args+=['-f',str(LAB/(name+'.yaml'))]
    return k(*args)


def wait(fn,timeout=90):
    stop=time.monotonic()+timeout
    while time.monotonic()<stop:
        result=fn()
        if result:return result
        time.sleep(0.3)
    raise AssertionError('Timed out waiting for '+getattr(fn,'__name__','observation'))


def ready(p):
    return p and not p['metadata'].get('deletionTimestamp') and any(
        c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions',[]))


def pod_for(app,old_uid=None):
    return next((p for p in get('pods',selector='app='+app)['items']
                 if ready(p) and p['metadata']['uid']!=old_uid),None)


def rollout(name):
    k('-n',NS,'rollout','status','deployment/'+name,'--timeout=150s')


def request(url,timeout=3):
    return command('-n',NS,'exec','client','--','wget','-qO-','-T',str(timeout),url,check=False)


def save(name,value):
    OUT[name]=value
    RECORD.write_text(json.dumps(OUT,indent=2)+'\n')
    print(name+' checked.',flush=True)


def label(deployment):
    return next(v['value'] for v in deployment['spec']['template']['spec']['containers'][0]['env']
                if v['name']=='REVISION')


def rolling_updates():
    apply('web-a');rollout('web')
    a=get('deployment','web');old_rs={p['metadata']['uid'] for p in get('pods',selector='app=web')['items'] if ready(p)}
    sampler=subprocess.Popen(BASE+['-n',NS,'exec','client','--','sh','-c',
        'for i in $(seq 90); do wget -qO- -T 2 http://web.operations-lab.svc/ || echo COURSE_REQUEST_FAILED; sleep 0.2; done'],
        text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    time.sleep(0.5)
    apply('web-b')
    samples=[]
    def complete():
        d=get('deployment','web');s=d.get('status',{})
        samples.append(dict(available=s.get('availableReplicas',0),updated=s.get('updatedReplicas',0),
                            terminating=s.get('terminatingReplicas',0)))
        return s.get('observedGeneration',0)>=d['metadata']['generation'] and s.get('updatedReplicas')==2 and s.get('availableReplicas',0)>=2 and s.get('replicas')==2
    wait(complete,timeout=90);rollout('web')
    text,err=sampler.communicate(timeout=35)
    assert 'revision-a' in text and 'revision-b' in text,(text,err)
    newer=get('deployment','web');assert label(newer)=='revision-b'
    assert min(s['available'] for s in samples)>=2,samples
    ready_uids={p['metadata']['uid'] for p in get('pods',selector='app=web')['items'] if ready(p)}
    assert not old_rs & ready_uids
    save('rolling_updates',dict(old_revision=a['metadata']['annotations']['deployment.kubernetes.io/revision'],
         new_revision=newer['metadata']['annotations']['deployment.kubernetes.io/revision'],
         sampled_available_floor=min(s['available'] for s in samples),both_template_versions_observed=True,
         sampled_http_responses=len(text.splitlines()),sampled_http_failures=text.count('COURSE_REQUEST_FAILED'),
         old_ready_pods_replaced=True,global_zero_downtime_proven=False))


def rollbacks():
    good=get('deployment','web');good_rev=good['metadata']['annotations']['deployment.kubernetes.io/revision'];good_label=label(good)
    try:
        apply('web-broken')
        def exceeded():
            d=get('deployment','web')
            return d if any(c['type']=='Progressing' and c['status']=='False' and c.get('reason')=='ProgressDeadlineExceeded'
                            for c in d.get('status',{}).get('conditions',[])) else None
        failed=wait(exceeded,timeout=70)
        assert label(failed)=='broken-readiness'
        assert failed['status'].get('availableReplicas',0)>=2
        response=request('http://web.operations-lab.svc/')
        assert response.returncode==0 and good_label in response.stdout
        failure_reason='ProgressDeadlineExceeded'
    finally:
        k('-n',NS,'rollout','undo','deployment/web','--to-revision='+good_rev)
        rollout('web')
    restored=get('deployment','web');assert label(restored)==good_label
    save('rollbacks',dict(progress_deadline_reported=failure_reason,automatic_template_rollback_occurred=False,
         old_available_replicas_retained=True,explicit_target_revision=good_rev,
         restored_version=good_label,resulting_revision=restored['metadata']['annotations']['deployment.kubernetes.io/revision'],
         external_data_or_config_restore_tested=False))


def graceful_termination():
    apply('drain-web');rollout('drain-web');old=wait(lambda:pod_for('drain-web'));name=old['metadata']['name']
    log_stream=subprocess.Popen(BASE+['-n',NS,'logs',name,'-f','--timestamps'],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    slow=subprocess.Popen(BASE+['-n',NS,'exec','client','--','wget','-qO-','-T','12',
        'http://'+old['status']['podIP']+':8080/slow?seconds=4'],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    wait(lambda:'slow_started' in k('-n',NS,'logs',name),timeout=12)
    delete=subprocess.Popen(BASE+['-n',NS,'delete','pod',name,'--wait=true'],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    observed=False;stop=time.monotonic()+3
    while time.monotonic()<stop:
        for s in get('endpointslices',selector='kubernetes.io/service-name=drain-web')['items']:
            for e in s.get('endpoints',[]):
                if e.get('targetRef',{}).get('uid')==old['metadata']['uid'] and e.get('conditions',{}).get('terminating'):
                    observed=True
        if observed:break
        time.sleep(0.1)
    output,_=slow.communicate(timeout=20);assert slow.returncode==0,output
    delete.communicate(timeout=25);assert delete.returncode==0
    logs,_=log_stream.communicate(timeout=20)
    assert 'drain_requested' in logs and 'stop_signal_received' in logs and 'shutdown_complete' in logs,logs
    assert logs.index('drain_requested')<logs.index('stop_signal_received')<logs.index('shutdown_complete')
    replacement=wait(lambda:pod_for('drain-web',old['metadata']['uid']))
    save('graceful_termination',dict(inflight_request_completed=True,prestop_before_stop_signal=True,
         application_shutdown_completed=True,terminating_endpoint_observed=observed,
         replacement_uid_changed=True,grace_seconds=15,node_failure_or_force_deletion_tested=False))


def disruption_budgets():
    apply('budget-web','budget');rollout('budget-web')
    wait(lambda:get('pdb','budget-web').get('status',{}).get('currentHealthy')==2)
    old=wait(lambda:pod_for('budget-web'));name=old['metadata']['name']
    payload=json.dumps(dict(apiVersion='policy/v1',kind='Eviction',metadata=dict(name=name,namespace=NS)))
    path='/api/v1/namespaces/'+NS+'/pods/'+name+'/eviction'
    denied=command('create','--raw',path,'-f','-',data=payload,check=False)
    assert denied.returncode!=0 and 'disruption budget' in denied.stderr.lower(),denied.stderr
    assert not get('pod',name)['metadata'].get('deletionTimestamp')
    try:
        k('-n',NS,'patch','pdb/budget-web','--type=merge','-p','{"spec":{"minAvailable":1}}')
        wait(lambda:get('pdb','budget-web').get('status',{}).get('disruptionsAllowed',0)>=1)
        k('create','--raw',path,'-f','-',data=payload)
        wait(lambda:get('pod',name,missing=True) is None)
        wait(lambda:len([p for p in get('pods',selector='app=budget-web')['items'] if ready(p)])==2)
    finally:
        k('-n',NS,'patch','pdb/budget-web','--type=merge','-p','{"spec":{"minAvailable":2}}')
    wait(lambda:get('pdb','budget-web').get('status',{}).get('disruptionsAllowed')==0)
    save('disruption_budgets',dict(min_available_two_blocked_eviction=True,relaxed_budget_allowed_eviction=True,
         controller_restored_two_ready=True,strict_budget_restored=True,node_drain_performed=False,
         involuntary_disruption_protection_tested=False))


def logs():
    k('-n',NS,'delete','pod/log-demo','--ignore-not-found','--wait=true')
    apply('log-demo');initial=get('pod','log-demo')['metadata']['uid']
    def restarted():
        p=get('pod','log-demo')
        return p if ready(p) and any(c.get('restartCount',0)>=1 for c in p['status'].get('containerStatuses',[])) else None
    pod=wait(restarted,timeout=100)
    previous=k('-n',NS,'logs','log-demo','-c','app','--previous')
    def current_events():
        text=k('-n',NS,'logs','log-demo','-c','app','--timestamps','--tail=30')
        return text if 'second_attempt_stdout' in text and 'second_attempt_stderr' in text else None
    current=wait(current_events,timeout=20)
    assert 'first_attempt_stdout' in previous and 'first_attempt_stderr' in previous
    assert 'second_attempt_stdout' in current and 'second_attempt_stderr' in current
    assert pod['metadata']['uid']==initial
    save('logs',dict(restart_count=pod['status']['containerStatuses'][0]['restartCount'],same_pod_uid=True,
         previous_container_logs_available=True,current_container_logs_available=True,
         stdout_and_stderr_captured=True,central_log_shipping_or_retention_tested=False))


def metrics_alerts():
    target=wait(lambda:pod_for('web'));base='http://'+target['status']['podIP']+':8080'
    def metrics():
        p=request(base+'/metrics');assert p.returncode==0;return p.stdout
    def count(text):
        return sum(float(v) for v in re.findall(r'^course_http_requests_total\{[^\n]+\} (\d+)$',text,re.M))
    before=metrics()
    for _ in range(5):assert request(base+'/').returncode==0
    assert request(base+'/fail').returncode!=0
    after=metrics();assert count(after)==count(before)+6
    assert 'course_inflight_requests' in after and 'course_request_duration_seconds_count' in after
    top=command('-n',NS,'top','pods',check=False)
    services=get('apiservices',ns=None)['items']
    api_available=any(a.get('spec',{}).get('group')=='metrics.k8s.io' for a in services)
    save('metrics_alerts',dict(application_counter_delta=6,synthetic_error_request_observed=True,
         duration_and_inflight_metrics_exposed=True,metrics_api_provider_registered=api_available,
         kubectl_top_succeeded=top.returncode==0,resource_metrics_are_not_full_monitoring=True,
         scrape_store_alert_evaluator_or_notification_tested=False))


def debugging():
    apply('debug-service')
    wait(lambda:len(get('endpointslices',selector='kubernetes.io/service-name=debug-web')['items'])>0)
    dns=command('-n',NS,'exec','client','--','nslookup','-type=A','debug-web.operations-lab.svc.cluster.local.',check=False)
    assert dns.returncode==0
    broken=request('http://debug-web.operations-lab.svc/');assert broken.returncode!=0
    target=wait(lambda:pod_for('web'))
    direct=request('http://'+target['status']['podIP']+':8080/');assert direct.returncode==0
    endpoint_ports={p['port'] for s in get('endpointslices',selector='kubernetes.io/service-name=debug-web')['items'] for p in s.get('ports',[])}
    assert endpoint_ports=={8081}
    k('-n',NS,'patch','service/debug-web','--type=json','-p','[{"op":"replace","path":"/spec/ports/0/targetPort","value":8080}]')
    wait(lambda:request('http://debug-web.operations-lab.svc/').returncode==0)
    save('debugging',dict(dns_resolved=True,service_failed_before_repair=True,direct_pod_port_succeeded=True,
         endpoint_target_port_before=8081,corrected_target_port=8080,service_request_after_repair=True,
         ephemeral_container_or_node_debug_tested=False))


def pod_autoscaling():
    apply('autoscale-web');rollout('autoscale-web');apply('hpa')
    services=get('apiservices',ns=None)['items'];metrics=any(a.get('spec',{}).get('group')=='metrics.k8s.io' for a in services)
    try:
        def active_condition():
            return next((c for c in get('hpa','autoscale-web').get('status',{}).get('conditions',[]) if c['type']=='ScalingActive'),None)
        condition=wait(active_condition,timeout=70)
        if not metrics:assert condition['status']=='False' and condition['reason']=='FailedGetResourceMetric',condition
    finally:
        k('-n',NS,'delete','hpa/autoscale-web','--ignore-not-found')
    vpa=bool(get('customresourcedefinitions',ns=None,selector=None)['items']) and bool(k('api-resources','--api-group=autoscaling.k8s.io','-o','name'))
    apply('autoscale-request-b');rollout('autoscale-web')
    cpu=get('deployment','autoscale-web')['spec']['template']['spec']['containers'][0]['resources']['requests']['cpu']
    assert cpu=='40m'
    save('pod_autoscaling',dict(hpa_api_accepted=True,scaling_active_status=condition['status'],
         scaling_active_reason=condition['reason'],metrics_provider_registered=metrics,
         hpa_replica_scaling_tested=False,hpa_removed_after_observation=True,
         vpa_api_available=vpa,vpa_recommendation_or_update_tested=False,
         manual_cpu_request_changed_to=cpu,manual_change_is_not_vpa_actuation=True))


def node_autoscaling():
    apply('capacity-waiter')
    def unscheduled():
        p=get('pod','capacity-waiter')
        return p if any(c['type']=='PodScheduled' and c['status']=='False' and c.get('reason')=='Unschedulable' for c in p['status'].get('conditions',[])) else None
    pod=wait(unscheduled)
    message=next(c.get('message','') for c in pod['status']['conditions'] if c['type']=='PodScheduled')
    assert 'Insufficient cpu' in message
    save('node_autoscaling',dict(requested_cpu='3',node_allocatable_cpu=NODE['status']['allocatable']['cpu'],
         pending_due_to_insufficient_cpu=True,node_count=len(get('nodes',ns=None)['items']),
         local_kind_has_no_provider_autoscaling_setup=True,provider_provisioning_or_consolidation_tested=False))


SECTIONS={fn.__name__:fn for fn in [rolling_updates,rollbacks,graceful_termination,disruption_budgets,logs,
                                   metrics_alerts,debugging,pod_autoscaling,node_autoscaling]}
parser=argparse.ArgumentParser(description=__doc__)
selection=parser.add_mutually_exclusive_group()
selection.add_argument('--section',choices=list(SECTIONS))
selection.add_argument('--from-section',choices=list(SECTIONS))
args=parser.parse_args()
nodes=get('nodes',ns=None)['items'];assert len(nodes)==1 and nodes[0]['metadata']['name']=='k8s-visual-lab-control-plane'
NODE=nodes[0]
# Publish current source bytes and replace web so ConfigMap edits are actually adopted.
subprocess.run(['sh',str(LAB/'prepare.sh')],cwd=ROOT,check=True,timeout=240)
OUT['environment']=dict(verified_on=datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),
    context='kind-k8s-visual-lab',nodes=1,node_version=NODE['status']['nodeInfo']['kubeletVersion'])
selected=([args.section] if args.section else list(SECTIONS)[list(SECTIONS).index(args.from_section):] if args.from_section else list(SECTIONS))
for section in selected:SECTIONS[section]()
save('previous_course',{ns:get('deployment','web',ns=ns)['status'].get('readyReplicas',0)
                        for ns in ['learn','visual-dev','visual-prod','connectivity-lab']})
print('Recorded '+str(RECORD),flush=True)
