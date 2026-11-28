"""Offline staff-engineering exercises. No Kubernetes, etcd or provider calls.

A quorum model is not Raft; a public JSON round trip is not an etcd or database
restore; arithmetic and policy models are not admission, billing or monitoring.
"""
import argparse,copy,hashlib,json,math,re,tempfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/45-52-staff'

def quorum():
    q=lambda voters:voters//2+1
    assert (q(3),q(4),q(5))==(2,3,3)
    tolerance={str(n):n-q(n) for n in [3,4,5]}
    assert tolerance=={'3':1,'4':1,'5':2}
    assert 3>=q(5) and 2<q(5)
    assert all(size<q(5) for size in [2,2,1])
    return dict(voters_3_4_5_quorums=[2,3,3],failure_tolerance=tolerance,
                majority_partition_of_five_can_progress=True,partition_2_2_1_has_no_majority=True,
                caveat='Counts only configured voters and assumed communicating groups; not a consensus or failure experiment.')

def recovery():
    # Public fake business records. Never use an actual cluster data directory.
    state={'orders':[{'id':'o1','total':10},{'id':'o2','total':20}],
           'payments':[{'orderId':'o1','amount':10},{'orderId':'o2','amount':20}]}
    raw=json.dumps(state,sort_keys=True).encode();digest=hashlib.sha256(raw).hexdigest()
    with tempfile.TemporaryDirectory(prefix='course-staff-recovery-') as td:
        target=Path(td)/'restored-public-state.json';target.write_bytes(raw)
        assert hashlib.sha256(target.read_bytes()).hexdigest()==digest
        restored=json.loads(target.read_bytes());assert restored==state
    orders={v['id']:v['total'] for v in restored['orders']}
    assert all(orders[p['orderId']]==p['amount'] for p in restored['payments'])
    assert hashlib.sha256(raw+b'corruption').hexdigest()!=digest
    stages={'detect':5,'provision':10,'restore':7,'application_start':8,'validate':12}
    return dict(public_json_round_trip_passed=True,integrity_mismatch_detected=True,public_record_invariants_passed=True,
                potential_loss_interval_minutes=20,rpo_target_minutes=15,rpo_met=False,
                sequential_recovery_stage_minutes=stages,model_recovery_minutes=sum(stages.values()),
                rto_target_minutes=30,rto_met=False,etcd_pv_or_database_restore_tested=False)

# Deliberately small catalogue. This cannot discover every removed API or any live client.
REMOVED={('policy/v1beta1','PodDisruptionBudget'):25,
         ('networking.k8s.io/v1beta1','Ingress'):22,
         ('batch/v1beta1','CronJob'):25}
def upgrades():
    target_minor=37;legacy=list(yaml.safe_load_all((LAB/'legacy-apis.example.yaml').read_text()))
    blocked=[dict(kind=d['kind'],apiVersion=d['apiVersion'],removed_in='1.'+str(REMOVED[(d['apiVersion'],d['kind'])]))
             for d in legacy if REMOVED.get((d.get('apiVersion'),d.get('kind')),999)<=target_minor]
    assert len(blocked)==2
    apis=[36,37]
    allowed=[v for v in range(30,40) if all(v<=a and a-v<=3 for a in apis)]
    assert allowed==[34,35,36] and 37 not in allowed
    modern=yaml.safe_load((LAB/'migrated-pdb.example.yaml').read_text())
    assert modern['apiVersion']=='policy/v1' and modern['spec']['selector']['matchLabels']=={'app':'web'}
    return dict(target='1.37',catalogue_findings=blocked,api_servers=['1.36','1.37'],
                kubelet_allowed_minors=['1.'+str(v) for v in allowed],
                selector_semantics_review_required=True,cluster_upgrade_or_admission_tested=False)

def failure_domains():
    zones={'a':dict(slots=4,replicas=2),'b':dict(slots=4,replicas=2),'c':dict(slots=4,replicas=2)}
    desired=6;remaining=[v for key,v in zones.items() if key!='a']
    capacity=sum(v['slots'] for v in remaining);running=sum(v['replicas'] for v in remaining)
    assert capacity==8 and running==4 and capacity>=desired
    # Exact arithmetic for this selected topology-spread case, not a scheduler simulator.
    min_domains=3;global_min=0 if len(remaining)<min_domains else min(v['replicas'] for v in remaining)
    skew_after_one=remaining[0]['replicas']+1-global_min
    assert skew_after_one==3 and skew_after_one>1
    return dict(zone_lost='a',desired=desired,surviving_running=running,surviving_slots=capacity,
                aggregate_capacity_sufficient=True,selected_min_domains=3,global_minimum=global_min,
                proposed_skew=skew_after_one,selected_hard_spread_case_allows_replacement=False,
                actual_scheduling_storage_or_zone_failure_tested=False)

def tenancy():
    quotas=list(yaml.safe_load_all((LAB/'tenant-budget.example.yaml').read_text()))
    assert quotas[0]['spec']['hard']['requests.cpu']=='2'
    assert quotas[1]['spec']['limits'][0]['defaultRequest']['cpu']=='100m'
    used=0;admitted=[]
    for _ in range(6):
        okay=used+400<=2000;admitted.append(okay)
        if okay:used+=400
    assert admitted==[True]*5+[False] and used==2000
    return dict(cpu_quota_millis=2000,each_request_millis=400,model_admissions=admitted,
                final_accounted_requests_millis=used,namespace_is_complete_isolation=False,
                quota_reserves_worker_capacity=False,actual_quota_admission_or_security_tested=False)

def minimum_nodes(pods,node_cpu,node_memory):
    """Exhaustive packing for tiny teaching inputs; no affinity/storage/Pod overhead model."""
    pods=sorted(pods,key=lambda p:(p[0],p[1]),reverse=True)
    assert all(c<=node_cpu and m<=node_memory for c,m in pods)
    def fits(count):
        bins=[[0,0] for _ in range(count)]
        def place(i):
            if i==len(pods):return True
            seen=set();c,m=pods[i]
            for b in bins:
                shape=tuple(b)
                if shape in seen:continue
                seen.add(shape)
                if b[0]+c<=node_cpu and b[1]+m<=node_memory:
                    b[0]+=c;b[1]+=m
                    if place(i+1):return True
                    b[0]-=c;b[1]-=m
            return False
        return place(0)
    return next(count for count in range(1,len(pods)+1) if fits(count))

def capacity_cost():
    base=[(1000,2048)]*6
    packed=minimum_nodes(base,3700,7680);surge=minimum_nodes(base+[(1000,2048)],3700,7680)
    fragmentation=minimum_nodes([(1600,1024)]*3,3000,4096)
    assert packed==2 and surge==3 and fragmentation==3
    aggregate=math.ceil(4800/3000);assert aggregate==2
    cost=Decimal(3)*Decimal('.25')*730+Decimal(120)
    assert cost==Decimal('667.50')
    return dict(base_minimum_nodes=packed,one_surge_pod_minimum_nodes=surge,
                nodes_to_survive_one_node_loss_for_base=3,base_and_surge_after_one_loss_need_initial_nodes=4,
                fragmentation_actual_nodes=fragmentation,fragmentation_aggregate_cpu_lower_bound=aggregate,
                illustrative_total_currency_units=str(cost),hours=730,rates_are_synthetic=True,
                provider_billing_or_actual_utilization_tested=False)

def slo_ratio(eligible,bad):
    if eligible==0:return None
    if not 0<=bad<=eligible:raise ValueError('Invalid event counts')
    return (Decimal(eligible)-Decimal(bad))/Decimal(eligible)

def slos():
    objective=Decimal('.999');allowed=1-objective;total=1000000;bad=400
    ratio=slo_ratio(total,bad);budget=Decimal(total)*allowed
    burn_1h=(Decimal(200)/10000)/allowed;burn_5m=(Decimal(50)/2000)/allowed
    assert ratio==Decimal('.9996') and budget==1000 and budget-bad==600
    assert burn_1h==20 and burn_5m==25
    example_alert=burn_1h>Decimal('14.4') and burn_5m>Decimal('14.4')
    assert example_alert and slo_ratio(0,0) is None
    return dict(target_percent='99.9',window='30 days',eligible=total,bad=bad,
                measured_sli_percent=str(ratio*100),allowed_bad_events=int(budget),remaining_bad_events=int(budget-bad),
                current_1h_burn=str(burn_1h),current_5m_burn=str(burn_5m),example_multiwindow_gate_fires=example_alert,
                no_events_result='unknown',live_telemetry_alert_evaluation_or_delivery_tested=False)

def render_contract(c):
    expected={'contractVersion','service','namespace','owner','image','replicas','cpuMillis','memoryMiB','sloRef'}
    if set(c)!=expected:raise ValueError('Unsupported or missing contract fields')
    if c['contractVersion']!='v1':raise ValueError('Unsupported contract version')
    for key in ['service','namespace','owner','sloRef']:
        if not isinstance(c[key],str) or not re.fullmatch('[a-z][a-z0-9-]{0,49}',c[key]):raise ValueError('Invalid '+key)
    if not re.fullmatch(r'[^\s@]+@sha256:[0-9a-f]{64}',c['image']):raise ValueError('Explicit SHA-256 image reference required')
    for key,lo,hi in [('replicas',2,6),('cpuMillis',100,2000),('memoryMiB',64,4096)]:
        if type(c[key]) is not int or not lo<=c[key]<=hi:raise ValueError('Unsupported '+key)
    labels={'app.kubernetes.io/name':c['service'],'course.example/owner':c['owner']}
    # Ownership is metadata, not the immutable workload identity selector.
    selector={'app.kubernetes.io/name':c['service']}
    deployment={'apiVersion':'apps/v1','kind':'Deployment','metadata':{'name':c['service'],'namespace':c['namespace'],'labels':labels,'annotations':{'course.example/slo-ref':c['sloRef']}},
      'spec':{'replicas':c['replicas'],'selector':{'matchLabels':selector},'template':{'metadata':{'labels':labels},'spec':{'containers':[{'name':'web','image':c['image'],'ports':[{'name':'http','containerPort':8080}],
      'resources':{'requests':{'cpu':str(c['cpuMillis'])+'m','memory':str(c['memoryMiB'])+'Mi'}}}]}}}}
    service={'apiVersion':'v1','kind':'Service','metadata':{'name':c['service'],'namespace':c['namespace']},'spec':{'selector':selector,'ports':[{'port':80,'targetPort':'http'}]}}
    return [deployment,service]

def platform():
    c=yaml.safe_load((LAB/'workload-contract.example.yaml').read_text());rendered=render_contract(c)
    assert rendered[0]['spec']['selector']['matchLabels']==rendered[1]['spec']['selector']
    rejected=[]
    for case,patch in [('unsupported-version',{'contractVersion':'v2'}),('unknown-knob',{'privileged':True}),('missing-artifact-identity',{'image':'web:latest'}),('outside-budget',{'cpuMillis':9000})]:
        try:render_contract({**c,**patch})
        except ValueError:rejected.append(case)
        else:raise AssertionError(case+' not rejected')
    assert len(rejected)==4
    return dict(local_contract_rendered=True,rendered_kinds=[v['kind'] for v in rendered],rejected_cases=rejected,
                actual_crd_admission_controller_or_application_tested=False)

SECTIONS={f.__name__:f for f in [quorum,recovery,upgrades,failure_domains,tenancy,capacity_cost,slos,platform]}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--section',choices=SECTIONS);p.add_argument('--render-contract',action='store_true');args=p.parse_args()
    if args.render_contract:
        print(yaml.safe_dump_all(render_contract(yaml.safe_load((LAB/'workload-contract.example.yaml').read_text())),sort_keys=False));raise SystemExit(0)
    result={'verified_on':datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),'mode':'offline models and public-file exercise; no cluster mutations',
       'checks':{name:fn() for name,fn in SECTIONS.items() if not args.section or name==args.section},
       'scope_limits':['No live etcd, quorum loss, snapshot restore or database recovery','No Kubernetes upgrade, target-server admission, zone loss or tenant enforcement','No cloud billing or live monitoring/alert notification','No custom API, access grants or platform controller installed']}
    suffix='-'+args.section if args.section else ''
    (LAB/('verification'+suffix+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
