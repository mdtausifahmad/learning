"""Observe Concepts 20-29 in the explicit, single-node local course cluster.

Uses only named resources-lab fixtures. --section NAME reruns one experiment.
The bounded OOM uses a 32Mi container limit; no Node pressure is induced.
The taint test temporarily adds one NoSchedule taint and removes it in finally.
PVCs and their teaching data are retained; the CronJob is left suspended.
"""
import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/20-29-resources'
NS = 'resources-lab'
BASE = ['kubectl', '--kubeconfig', str(ROOT/'labs/07-local-cluster/.state/kubeconfig'),
        '--context', 'kind-k8s-visual-lab']
RECORD = LAB/'verification.json'
OUT = json.loads(RECORD.read_text()) if RECORD.exists() else {}
TAINT = 'learning.example.com/resources'


def k(*args, optional=False):
    result = subprocess.run(BASE+list(args), text=True, capture_output=True, timeout=150)
    if result.returncode and not optional:
        raise RuntimeError(' '.join(args[:4])+': '+result.stderr.strip())
    return result.stdout.strip() if result.returncode == 0 else None


def get(kind, name=None, ns=NS, selector=None):
    args = ['get', kind]
    if ns:
        args = ['-n', ns]+args
    if name:
        args.append(name)
    if selector:
        args += ['-l', selector]
    return json.loads(k(*args, '-o', 'json'))


def apply(*names):
    args = ['apply']
    for name in names:
        args += ['-f', str(LAB/(name+'.yaml'))]
    k(*args)


def remove(kind, *names):
    k('-n', NS, 'delete', kind, *names, '--ignore-not-found', '--wait=true')


def wait(fn, timeout=90):
    stop = time.monotonic()+timeout
    while time.monotonic() < stop:
        value = fn()
        if value:
            return value
        time.sleep(0.6)
    raise AssertionError('Timed out waiting for '+getattr(fn, '__name__', 'observation'))


def is_ready(pod):
    return not pod['metadata'].get('deletionTimestamp') and any(
        c['type'] == 'Ready' and c['status'] == 'True'
        for c in pod['status'].get('conditions', []))


def ready_pod(app):
    return next((p for p in get('pods', selector='app='+app)['items'] if is_ready(p)), None)


def pending(name):
    p = get('pod', name)
    return p if any(c['type'] == 'PodScheduled' and c['status'] == 'False'
                    and c.get('reason') == 'Unschedulable'
                    for c in p['status'].get('conditions', [])) else None


def scheduled_reason(p):
    return next(c.get('message', '') for c in p['status']['conditions'] if c['type'] == 'PodScheduled')


def check(section, value):
    OUT[section] = value
    RECORD.write_text(json.dumps(OUT, indent=2)+'\n')
    print(section+' checked.', flush=True)


def ready_named(name):
    k('-n', NS, 'wait', '--for=condition=Ready', 'pod/'+name, '--timeout=90s')
    return get('pod', name)


def resources():
    remove('pod', 'request-too-large', 'limited-reader', 'bounded-oom')
    apply('resources')
    large = wait(lambda: pending('request-too-large'))
    assert 'Insufficient cpu' in scheduled_reason(large)
    limited = ready_named('limited-reader')
    cpu = k('-n', NS, 'exec', 'limited-reader', '--', 'cat', '/sys/fs/cgroup/cpu.max')
    memory = k('-n', NS, 'exec', 'limited-reader', '--', 'cat', '/sys/fs/cgroup/memory.max')
    assert int(cpu.split()[0]) / int(cpu.split()[1]) == 0.1
    assert memory == str(32*1024*1024)
    def terminated():
        p = get('pod', 'bounded-oom')
        return next((s['state']['terminated'] for s in p['status'].get('containerStatuses', [])
                     if 'terminated' in s['state']), None)
    end = wait(terminated)
    assert end['reason'] == 'OOMKilled', end
    check('resources', dict(oversized_request_unschedulable=True, requested_cpu='1000',
          node_allocatable_cpu=NODE['status']['allocatable']['cpu'], cpu_max=cpu,
          memory_max_bytes=int(memory), bounded_container_oom_reason=end['reason'],
          node_pressure_induced=False, cpu_throttling_benchmarked=False))


def qos():
    remove('pod', 'qos-besteffort', 'qos-burstable', 'qos-guaranteed')
    apply('qos')
    classes = {}
    for name in ['qos-besteffort', 'qos-burstable', 'qos-guaranteed']:
        classes[name] = ready_named(name)['status']['qosClass']
    assert list(classes.values()) == ['BestEffort', 'Burstable', 'Guaranteed']
    k('create', '--raw', '/api/v1/namespaces/'+NS+'/pods/qos-besteffort/eviction', '-f', str(LAB/'eviction.json'))
    assert get('pods', selector=None)['items'] is not None
    wait(lambda: k('-n', NS, 'get', 'pod/qos-besteffort', '--ignore-not-found', '-o', 'name') == '')
    check('qos', dict(classes=classes, explicit_api_eviction_completed=True,
                      node_pressure_eviction_tested=False, oom_and_eviction_are_different=True))


def scheduling():
    remove('pod', 'scheduler-ok', 'selector-miss')
    apply('scheduling')
    ok = ready_named('scheduler-ok')
    miss = wait(lambda: pending('selector-miss'))
    check('scheduling', dict(bound_node=ok['spec']['nodeName'],
          selector_miss_unschedulable=True, selector_reason=scheduled_reason(miss),
          running_pod_migration_tested=False))


def placement():
    remove('deployment', 'anti-demo', 'spread-demo')
    remove('pod', 'affinity-client')
    apply('affinity', 'spread')
    def split(app):
        pods = get('pods', selector='app='+app)['items']
        running = [p for p in pods if is_ready(p)]
        unscheduled = [p for p in pods if any(c['type']=='PodScheduled' and c['status']=='False'
                       for c in p['status'].get('conditions', []))]
        return (running, unscheduled) if len(running)==1 and len(unscheduled)==1 else None
    anti = wait(lambda: split('anti-demo'))
    spread = wait(lambda: split('spread-demo'))
    client = ready_named('affinity-client')
    assert client['spec']['nodeName'] == anti[0][0]['spec']['nodeName']
    check('placement', dict(anti_affinity_ready=1, anti_affinity_unscheduled=1,
          required_affinity_client_colocated=True, spread_ready=1, spread_unscheduled=1,
          spread_min_domains=2, actual_hostname_domains=1, multi_node_distribution_tested=False))
    remove('deployment', 'anti-demo', 'spread-demo')
    remove('pod', 'affinity-client')


def taints():
    assert not any(t['key']==TAINT for t in get('node', NODE_NAME, ns=None)['spec'].get('taints', [])), 'Unexpected existing teaching taint'
    remove('pod', 'taint-blocked', 'taint-tolerated')
    try:
        k('taint', 'node', NODE_NAME, TAINT+'=reserved:NoSchedule')
        apply('taints')
        blocked = wait(lambda: pending('taint-blocked'))
        assert 'taint' in scheduled_reason(blocked).lower()
        tolerated = ready_named('taint-tolerated')
        check('taints', dict(no_schedule_blocked_untolerated=True,
              tolerated_pod_bound=tolerated['spec']['nodeName']==NODE_NAME,
              no_execute_tested=False))
    finally:
        k('taint', 'node', NODE_NAME, TAINT+':NoSchedule-', optional=True)
    assert not any(t['key']==TAINT for t in get('node', NODE_NAME, ns=None)['spec'].get('taints', []))
    wait(lambda: is_ready(get('pod', 'taint-blocked')))
    OUT['taints']['teaching_taint_removed'] = True
    check('taints', OUT['taints'])


def storage():
    sc = get('storageclass', 'standard', ns=None)
    assert sc['volumeBindingMode']=='WaitForFirstConsumer'
    existing = k('-n', NS, 'get', 'pvc/course-data', '--ignore-not-found', '-o', 'name')
    apply('pvc')
    before = get('pvc', 'course-data')['status']['phase']
    apply('volume-reader')
    k('-n', NS, 'rollout', 'status', 'deployment/volume-reader', '--timeout=120s')
    reader = wait(lambda: ready_pod('volume-reader'))
    claim = get('pvc', 'course-data');pv = get('pv', claim['spec']['volumeName'], ns=None)
    assert claim['status']['phase']=='Bound'
    k('-n', NS, 'exec', reader['metadata']['name'], '--', 'sh', '-c',
      'printf "persistent teaching marker\\n" > /data/note; printf "temporary\\n" > /scratch/note')
    remove('pod', reader['metadata']['name'])
    newer = wait(lambda: ready_pod('volume-reader'))
    assert newer['metadata']['uid'] != reader['metadata']['uid']
    persistent = k('-n', NS, 'exec', newer['metadata']['name'], '--', 'cat', '/data/note')
    assert persistent=='persistent teaching marker'
    k('-n', NS, 'exec', newer['metadata']['name'], '--', 'test', '!', '-f', '/scratch/note')
    check('storage', dict(storage_class='standard', provisioner=sc['provisioner'],
          binding_mode=sc['volumeBindingMode'], initial_claim_phase=before,
          claim_was_new=not bool(existing), bound_pv=pv['metadata']['name'],
          reclaim_policy=pv['spec']['persistentVolumeReclaimPolicy'],
          pvc_data_survived_pod_replacement=True, empty_dir_data_survived=False,
          node_or_cluster_loss_tested=False, capacity_is_not_a_tested_quota=True))


def statefulsets():
    apply('statefulset')
    k('-n', NS, 'rollout', 'status', 'statefulset/ledger', '--timeout=150s')
    p0=get('pod', 'ledger-0');p1=get('pod','ledger-1')
    claims = {n:get('pvc', 'data-ledger-'+str(n))['metadata']['uid'] for n in [0,1]}
    # These markers are not written by the container's startup command.
    # Reading them after replacement proves more than regenerating an identity file.
    for ordinal in [0,1]:
        k('-n', NS, 'exec', 'ledger-'+str(ordinal), '--', 'sh', '-c',
          'printf "member-'+str(ordinal)+'-retained-marker\\n" > /data/retained-marker')
    remove('pod', 'ledger-0')
    def replaced():
        p=get('pod','ledger-0')
        return p if p['metadata']['uid']!=p0['metadata']['uid'] and is_ready(p) else None
    newer=wait(replaced)
    assert k('-n',NS,'exec','ledger-0','--','cat','/data/identity')=='ledger-0'
    assert k('-n',NS,'exec','ledger-0','--','cat','/data/retained-marker')=='member-0-retained-marker'
    assert get('pvc','data-ledger-0')['metadata']['uid']==claims[0]
    k('-n', NS, 'scale', 'statefulset/ledger', '--replicas=1')
    wait(lambda: k('-n',NS,'get','pod/ledger-1','--ignore-not-found','-o','name')=='')
    assert get('pvc','data-ledger-1')['metadata']['uid']==claims[1]
    k('-n',NS,'scale','statefulset/ledger','--replicas=2')
    k('-n',NS,'rollout','status','statefulset/ledger','--timeout=120s')
    assert get('pvc','data-ledger-1')['metadata']['uid']==claims[1]
    assert k('-n',NS,'exec','ledger-1','--','cat','/data/retained-marker')=='member-1-retained-marker'
    check('statefulsets',dict(names=['ledger-0','ledger-1'],replacement_uid_changed=True,
          ordinal_pvc_uid_preserved=True,identity_file_preserved=True,
          independent_data_marker_preserved=True,
          scale_down_retained_claim=True,scale_up_reused_claim=True,
          database_replication_or_fencing_tested=False))


def jobs():
    remove('job','batch-indexed','batch-fail')
    apply('jobs')
    k('-n',NS,'wait','--for=condition=Complete','job/batch-indexed','--timeout=120s')
    k('-n',NS,'wait','--for=condition=Failed','job/batch-fail','--timeout=120s')
    success=get('job','batch-indexed');failure=get('job','batch-fail')
    indexes=success['status']['completedIndexes'];assert indexes=='0-2'
    check('jobs',dict(completed_indexes=indexes,succeeded=success['status']['succeeded'],
          failed_job_reason=next(c.get('reason') for c in failure['status']['conditions'] if c['type']=='Failed'),
          failed_pods=failure['status'].get('failed'),exactly_once_side_effects_tested=False))


def cronjobs():
    apply('cronjob')
    remove('job','heartbeat-manual')
    k('-n',NS,'create','job','--from=cronjob/heartbeat','heartbeat-manual')
    k('-n',NS,'wait','--for=condition=Complete','job/heartbeat-manual','--timeout=90s')
    cron=get('cronjob','heartbeat');uid=cron['metadata']['uid']
    previous={j['metadata']['uid'] for j in get('jobs')['items']}
    try:
        k('-n',NS,'patch','cronjob/heartbeat','--type=merge','-p','{"spec":{"suspend":false}}')
        def scheduled():
            return next((j for j in get('jobs')['items'] if j['metadata']['uid'] not in previous
                and any(o['uid']==uid for o in j['metadata'].get('ownerReferences',[]))),None)
        observed=wait(scheduled,timeout=95)
    finally:
        k('-n',NS,'patch','cronjob/heartbeat','--type=merge','-p','{"spec":{"suspend":true}}')
    k('-n',NS,'wait','--for=condition=Complete','job/'+observed['metadata']['name'],'--timeout=90s')
    check('cronjobs',dict(manual_template_job_completed=True,controller_created_scheduled_job=True,
          scheduled_job=observed['metadata']['name'],
          scheduled_timestamp=observed['metadata'].get('annotations',{}).get('batch.kubernetes.io/cronjob-scheduled-timestamp'),
          time_zone='Etc/UTC',left_suspended=get('cronjob','heartbeat')['spec']['suspend'],
          overlap_or_missed_schedule_failure_tested=False))


def daemonsets():
    apply('daemonset')
    k('-n',NS,'rollout','status','daemonset/node-observer','--timeout=120s')
    daemon=get('daemonset','node-observer');old=wait(lambda:ready_pod('node-observer'))
    remove('pod',old['metadata']['name'])
    newer=wait(lambda:ready_pod('node-observer'))
    assert newer['metadata']['uid']!=old['metadata']['uid']
    check('daemonsets',dict(eligible_nodes=daemon['status']['desiredNumberScheduled'],
          ready=daemon['status']['numberReady'],pod_replaced_after_deletion=True,
          observed_node=newer['spec']['nodeName'],node_add_remove_tested=False,
          privileged_access_or_host_mounts_used=False))


parser=argparse.ArgumentParser(description=__doc__)
sections={f.__name__:f for f in [resources,qos,scheduling,placement,taints,storage,statefulsets,jobs,cronjobs,daemonsets]}
parser.add_argument('--section',choices=list(sections))
args=parser.parse_args()
nodes=get('nodes',ns=None)['items']
assert len(nodes)==1 and nodes[0]['metadata']['name']=='k8s-visual-lab-control-plane', 'This lab targets the named single-node course cluster only'
NODE=nodes[0];NODE_NAME=NODE['metadata']['name']
apply('namespace')
OUT['environment']=dict(verified_on=datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),context='kind-k8s-visual-lab',nodes=1,
    node_version=NODE['status']['nodeInfo']['kubeletVersion'])
for section in ([args.section] if args.section else sections):
    sections[section]()
check('previous_course', {ns:get('deployment','web',ns=ns)['status'].get('readyReplicas',0)
      for ns in ['learn','visual-dev','visual-prod','connectivity-lab']})
print('Recorded observations in '+str(RECORD),flush=True)
