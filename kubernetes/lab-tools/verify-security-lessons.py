"""Six bounded offline exercises. No credentials, Kubernetes API calls, or access changes."""
import argparse,copy,json,re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/53-58-security-extension'
def load(name):return list(yaml.safe_load_all((LAB/name).read_text()))

def authentication():
    sa,pod=load('identity.example.yaml')
    assert pod['spec']['serviceAccountName']==sa['metadata']['name']
    # Public synthetic metadata; no encoded/signed credential exists in this exercise.
    claims=dict(subject='system:serviceaccount:apps:web-reader',audience='course-api',expires=200,bound_uid='pod-a')
    def eligible(c,now=100,audience='course-api',uid='pod-a'):
        return c['audience']==audience and now<c['expires'] and c['bound_uid']==uid
    assert eligible(claims) and not eligible(claims,now=200)
    assert not eligible(claims,audience='other-api') and not eligible(claims,uid='pod-b')
    def automount(sa_value,pod_value):return pod_value if pod_value is not None else sa_value if sa_value is not None else True
    assert automount(False,None) is False and automount(False,True) is True
    assert automount(True,False) is False and pod['spec']['automountServiceAccountToken'] is False
    return dict(public_metadata_only=True,expiry_audience_bound_uid_cases=True,pod_automount_precedence=True,
                token_issued_or_signature_verified=False,live_authentication_tested=False)

def rbac():
    role,binding=load('rbac.example.yaml');identity=('ServiceAccount','apps','web-reader')
    def grants(roles,bindings,subject,namespace,verb,resource,name=None):
        for b in bindings:
            if b['kind']=='RoleBinding' and b['metadata']['namespace']!=namespace:continue
            if not any((s['kind'],s.get('namespace',''),s['name'])==subject for s in b['subjects']):continue
            ref=b['roleRef'];scope=b['metadata']['namespace'] if ref['kind']=='Role' else None
            candidates=[r for r in roles if r['kind']==ref['kind'] and r['metadata']['name']==ref['name'] and r['metadata'].get('namespace')==scope]
            for r in candidates:
                for rule in r['rules']:
                    if '' not in rule['apiGroups'] or verb not in rule['verbs'] or resource not in rule['resources']:continue
                    if 'resourceNames' in rule and name not in rule['resourceNames']:continue
                    return True
        return False
    q=lambda ns,v,res,n=None:grants([role],[binding],identity,ns,v,res,n)
    cases=[q('apps','get','configmaps','web-config'),q('apps','get','configmaps','other'),q('other','get','configmaps','web-config'),q('apps','list','configmaps'),q('apps','get','secrets','web-config')]
    assert cases==[True,False,False,False,False]
    empty=copy.deepcopy(role);empty['metadata']['name']='empty';empty['rules']=[]
    eb=copy.deepcopy(binding);eb['roleRef']['name']='empty'
    assert grants([role,empty],[binding,eb],identity,'apps','get','configmaps','web-config')
    cr=copy.deepcopy(role);cr['kind']='ClusterRole';cr['metadata'].pop('namespace');cb=copy.deepcopy(binding);cb['roleRef']['kind']='ClusterRole'
    assert grants([cr],[cb],identity,'apps','get','configmaps','web-config')
    assert not grants([cr],[cb],identity,'other','get','configmaps','web-config')
    return dict(selected_requests_granted=cases,empty_role_does_not_subtract=True,clusterrole_via_rolebinding_stays_namespaced=True,
                evaluator_scope='exact core-resource rules and ServiceAccount subjects only; no groups/wildcards/other authorizers',live_authorization_tested=False)

def pod_security():
    ns,pod=load('pod-security.example.yaml');assert ns['metadata']['labels']['pod-security.kubernetes.io/enforce-version']=='v1.37'
    def subset(p):
        s=p['spec'];sc=s.get('securityContext',{});viol=[]
        if sc.get('runAsNonRoot') is not True:viol.append('runAsNonRoot')
        if sc.get('seccompProfile',{}).get('type') not in ('RuntimeDefault','Localhost'):viol.append('seccomp')
        for c in s.get('containers',[])+s.get('initContainers',[])+s.get('ephemeralContainers',[]):
            ctx=c.get('securityContext',{})
            if ctx.get('privileged',False):viol.append('privileged')
            if ctx.get('allowPrivilegeEscalation') is not False:viol.append('allowPrivilegeEscalation')
            if 'ALL' not in ctx.get('capabilities',{}).get('drop',[]):viol.append('dropALL')
        return viol
    assert subset(pod)==[]
    bad=copy.deepcopy(pod);bad['spec']['containers'][0]['securityContext']['privileged']=True
    assert subset(bad)==['privileged']
    init=copy.deepcopy(pod);init['spec']['initContainers']=[{'name':'setup','securityContext':{}}]
    assert 'allowPrivilegeEscalation' in subset(init)
    return dict(selected_linux_fields_pass=True,privileged_and_unhardened_init_detected=True,
                full_pss_validator=False,actual_psa_or_runtime_tested=False)

def admission():
    policy,binding=load('admission.example.yaml');assert policy['spec']['validations'][0]['expression']=='object.spec.replicas <= 6'
    assert binding['spec']['policyName']==policy['metadata']['name'] and binding['spec']['validationActions']==['Warn','Audit']
    def evaluate(replicas,actions=('Deny',),has_binding=True,matching=True):
        if not has_binding or not matching:return 'not-evaluated'
        bad=replicas>6
        return 'rejected' if bad and 'Deny' in actions else 'warned-allowed' if bad and 'Warn' in actions else 'allowed'
    assert evaluate(6)=='allowed' and evaluate(7)=='rejected'
    assert evaluate(7,('Warn','Audit'))=='warned-allowed'
    assert evaluate(7,has_binding=False)=='not-evaluated' and evaluate(7,matching=False)=='not-evaluated'
    # Dependency failure is separate from a successfully evaluated false predicate.
    failures={'Fail':'rejected-on-evaluation-error','Ignore':'continue-on-evaluation-error'}
    assert failures['Fail']!=failures['Ignore']
    return dict(replica_predicate_cases_pass=True,binding_scope_and_warn_cases=True,dependency_failure_choices=failures,
                cel_engine_executed=False,live_policy_or_webhook_tested=False)

def normalize_spec(spec,schema):
    """Only this course's scalar fields: selected validation/default/pruning behavior."""
    props=schema['properties'];result={}
    for key in schema.get('required',[]):
        if key not in spec:raise ValueError('Missing '+key)
    for key,field in props.items():
        if key not in spec and 'default' not in field:continue
        value=spec.get(key,field.get('default'))
        if field['type']=='integer':
            if type(value) is not int or not field['minimum']<=value<=field['maximum']:raise ValueError(key)
        elif field['type']=='string':
            if not isinstance(value,str) or not re.search(field['pattern'],value):raise ValueError(key)
        result[key]=value
    return result

def crds():
    crd=load('webapp-crd.example.yaml')[0];obj=load('webapp.example.yaml')[0]
    v=crd['spec']['versions'];assert sum(bool(x.get('storage')) for x in v)==1 and v[0]['subresources']=={'status':{}}
    schema=v[0]['schema']['openAPIV3Schema']['properties']['spec']
    normalized=normalize_spec(obj['spec'],schema);assert normalized['replicas']==3
    assert normalize_spec({'image':obj['spec']['image']},schema)['replicas']==3
    assert 'unknownKnob' not in normalize_spec({**obj['spec'],'unknownKnob':True},schema)
    rejected=[]
    for name,patch in [('wrong-type',{'replicas':'3'}),('outside-bounds',{'replicas':7}),('mutable-image',{'image':'web:latest'})]:
        try:normalize_spec({**obj['spec'],**patch},schema)
        except ValueError:rejected.append(name)
        else:raise AssertionError(name)
    assert len(rejected)==3
    return dict(valid_example=True,selected_defaulting_and_pruning=True,rejected_cases=rejected,status_subresource_declared=True,
                api_server_schema_or_conversion_tested=False,controller_implicitly_created=False)

class OwnershipConflict(Exception):pass
class TemporaryFailure(Exception):pass

def reconcile(parent,children,external,fail_after_external=False):
    """Small in-memory loop; no informer, API concurrency, leader election or real provider."""
    uid=parent['metadata']['uid'];finalizer='course.example/cleanup';finalizers=parent['metadata'].setdefault('finalizers',[])
    if parent['metadata'].get('deletionTimestamp'):
        if finalizer in finalizers:
            external.discard(uid)  # Idempotent cleanup of this model's external allocation.
            finalizers.remove(finalizer)
        return
    if finalizer not in finalizers:finalizers.append(finalizer)
    external.add(uid)  # Stable UID is the teaching provider's idempotency key.
    if fail_after_external:raise TemporaryFailure('Simulated crash after external ensure')
    desired=parent['spec']['replicas']
    for kind in ['Deployment','Service']:
        key=(kind,parent['metadata']['name']);child=children.get(key)
        if child and child['ownerUID']!=uid:raise OwnershipConflict(kind)
        children[key]=dict(kind=kind,ownerUID=uid,replicas=desired if kind=='Deployment' else None)
    # The loop does not fake application readiness: no actual ready child was observed.
    parent['status']=dict(observedGeneration=parent['metadata']['generation'],availableReplicas=0,
                          conditions=[dict(type='Ready',status='Unknown',reason='AwaitingObservation',message='No runtime readiness observed in this model',lastTransitionTime='2026-11-28T12:00:00Z',observedGeneration=parent['metadata']['generation'])])

def controllers():
    parent=load('webapp.example.yaml')[0];parent['metadata'].update(uid='web-uid-1',generation=1);children={};external=set()
    try:reconcile(parent,children,external,fail_after_external=True)
    except TemporaryFailure:pass
    assert external=={'web-uid-1'} and len(children)==0 and parent['metadata']['finalizers']
    reconcile(parent,children,external);snapshot=copy.deepcopy((parent,children,external))
    reconcile(parent,children,external);assert snapshot==(parent,children,external) and len(external)==1
    children[('Deployment','web')]['replicas']=99;reconcile(parent,children,external)
    assert children[('Deployment','web')]['replicas']==3
    parent['spec']['replicas']=4;parent['metadata']['generation']=2
    assert parent['status']['observedGeneration']==1
    reconcile(parent,children,external);assert parent['status']['observedGeneration']==2 and children[('Deployment','web')]['replicas']==4
    assert parent['status']['conditions'][0]['status']=='Unknown'
    children[('Service','web')]['ownerUID']='other-owner'
    try:reconcile(parent,children,external)
    except OwnershipConflict:pass
    else:raise AssertionError('Ownership conflict missed')
    assert children[('Service','web')]['ownerUID']=='other-owner'
    parent['metadata']['deletionTimestamp']='2026-11-28T12:00:00Z';reconcile(parent,children,external)
    assert not external and not parent['metadata']['finalizers']
    reconcile(parent,children,external);assert not external
    return dict(retry_after_external_effect_no_duplicate=True,repeated_reconcile_stable=True,child_drift_repaired=True,
                new_generation_observed=True,readiness_not_fabricated=True,foreign_owner_conflict_detected=True,
                deletion_cleanup_idempotent=True,garbage_collection_simulated=False,live_controller_operator_or_external_provider_tested=False)

SECTIONS={f.__name__:f for f in [authentication,rbac,pod_security,admission,crds,controllers]}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--section',choices=SECTIONS);a=p.parse_args()
    result=dict(verified_on=datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),mode='bounded offline teaching models; no cluster or credential operations',
                checks={n:fn() for n,fn in SECTIONS.items() if not a.section or n==a.section},
                scope_limits=['No token issuance/signature verification, real authentication or RBAC grants','No full PSS validation, admission/CEL engine, webhook or runtime enforcement','No CRD registration/conversion or deployed controller/operator','In-memory examples do not model API concurrency, watch delivery, leader election, real garbage collection or provider guarantees'])
    suffix='-'+a.section if a.section else ''
    (LAB/('verification'+suffix+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
