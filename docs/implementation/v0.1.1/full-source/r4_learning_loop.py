"""HSK4 research learning loop: exact fixture selection, reviewed feedback, practice revisit.
Usage: python r4_learning_loop.py FIXTURE_ROOT SECONDARY CLOSURE COMMAND [--state FILE] [--day N] [--task N] [--modality MODE] [--fixture ID] [--attempt FILE]
State is readable JSON, no proficiency certification. Day is a caller-supplied study-day index.
"""
import argparse, collections, hashlib, json, pathlib, os, tempfile
P=pathlib.Path
MODES=('LISTEN','SPEAK','READ','WRITE')
PIN='d009435bb2c9b1e0243a2171e3608c116453d8b87828812f992036daebe52cf7'
def need(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(P(p).read_text())
def sha(p): return hashlib.sha256(P(p).read_bytes()).hexdigest()
def content_hash(x): return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load_catalog(root,secondary,closure):
    need(sha(closure)==PIN,'CLOSURE_PIN')
    c=read(closure); by={r['fixture_id']:r for r in c['records']}
    need(len(by)==139,'CLOSURE_COUNT')
    out={}
    for name,h in c['source_hashes'].items():
        p=secondary if name==P(secondary).name else P(root)/name
        need(sha(p)==h,'SOURCE_HASH:'+name)
        for t in read(p)['tasks']:
            if 'fixtures' in t:
                mats={m['material_id']:m for m in t['materials']}
                for f in t['fixtures']:
                    i=f['id']; r=by[i]
                    need((t['task_ordinal'],t['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256'],f['modality'])==(r['task_ordinal'],r['task_member_id'],r['descriptor_ordinal'],r['descriptor_sha256'],r['modality']),'DESCRIPTOR_BINDING')
                    need(i not in out and f['status']=='AUTHORED_NOT_EXECUTED','FIXTURE_STATUS')
                    out[i]=dict(r,title=t['title'],prompt=f['prompt'],reference=f['reference_points'],boundary=f['assessment_boundary'],evaluation_type=f['evaluation_type'],materials=[mats[k] for k in [f['material_id']]+f.get('additional_material_ids',[])],optional_vocabulary=t['optional_vocabulary_support'],textbook_refs=f['textbook_route_refs'])
            else:
                for f in t['descriptors']:
                    i=f['descriptor_id'];r=by[i]
                    need((t['n'],t['member_id'],f['ordinal'],f['modality'])==(r['task_ordinal'],r['task_member_id'],r['descriptor_ordinal'],r['modality']),'LEGACY_DESCRIPTOR_BINDING')
                    need(i not in out and f['status']=='AUTHORED_NOT_EXECUTED','LEGACY_STATUS')
                    out[i]=dict(r,title=t['title'],prompt=f['prompt'],reference=f['reference'],boundary=f['check'],evaluation_type='FACT_SLOTS' if f['modality'] in ('READ','LISTEN') else 'OPEN_'+f['modality'],materials=[{'material_id':i+'.M','genre':'LISTEN_SCRIPT' if f['modality']=='LISTEN' else 'ORIGINAL_TEXT','text':t['original_material']}],optional_vocabulary=[],textbook_refs=t['evidence'])
    need(set(out)==set(by) and collections.Counter(r['modality'] for r in out.values())=={'LISTEN':30,'SPEAK':52,'READ':30,'WRITE':27},'CATALOG_CLOSURE')
    return out
def fresh():
    return {'schema':'R4_C4_LEARNING_LOOP_V1','catalog_pin':PIN,'attempts':[]}
def empty_state():
    return {'attempt_count':0,'streak':0,'status':'UNPRACTICED','due_day':None,'last_missing':[],'last_review_day':None}
def derive(cat,ledger):
    need(ledger.get('schema')=='R4_C4_LEARNING_LOOP_V1' and ledger.get('catalog_pin')==PIN,'STATE_PIN')
    states={};seen=set();last=-1
    for a in ledger['attempts']:
        need(a['attempt_id'] not in seen,'DUPLICATE_ATTEMPT')
        seen.add(a['attempt_id']);need(a['day']>=last,'DAY_REGRESSION');last=a['day']
        f=cat[a['fixture_id']];validate(f,a)
        s=states.get(a['fixture_id'],empty_state());s=dict(s)
        # An unevaluated or simulated record never changes real-practice progress.
        if a['evidence_kind']!='OBSERVED_PRACTICE' or 'UNASSESSED' in a['point_results']:continue
        missing=[i for i,x in enumerate(a['point_results']) if x!='MET']
        s['attempt_count']+=1;s['last_missing']=missing
        previous_due=s['due_day'];previous_status=s['status'];s['last_review_day']=a['day']
        if missing:
            s.update(streak=0,status='NEEDS_REVIEW',due_day=a['day']+1)
        else:
            early=previous_status=='PRACTICED_ALL_POINTS' and previous_due is not None and a['day']<previous_due
            if not early:s['streak']+=1
            interval=(3,7,14,30)[min(s['streak']-1,3)]
            s.update(status='PRACTICED_ALL_POINTS',due_day=previous_due if early else a['day']+interval)
        states[a['fixture_id']]=s
    return states
def validate(f,a):
    need(isinstance(a.get('attempt_id'),str) and a['attempt_id'] and type(a.get('day')) is int and a['day']>=0,'ATTEMPT_ID_DAY')
    need(a.get('fixture_id')==f['fixture_id'] and a.get('descriptor_sha256')==f['descriptor_sha256'],'ATTEMPT_BINDING')
    need(a.get('evidence_kind') in ('OBSERVED_PRACTICE','SIMULATED_TEST'),'EVIDENCE_KIND')
    need(a.get('reviewer_role') in ('HUMAN_REVIEWER','SELF_REVIEWER','SIMULATED_TEST'),'REVIEWER')
    need((a['evidence_kind']=='SIMULATED_TEST')==(a['reviewer_role']=='SIMULATED_TEST'),'SIMULATION_ISOLATION')
    need(isinstance(a.get('evidence_ref'),str) and a['evidence_ref'].strip(),'EVIDENCE_REF_REQUIRED')
    allowed={'LISTEN':{'LIVE_READ_ALOUD','ACTUAL_AUDIO'},'SPEAK':{'LIVE_ORAL','ACTUAL_AUDIO'},'READ':{'READ_TEXT'},'WRITE':{'WRITTEN_RESPONSE'}}[f['modality']]
    need(a.get('delivery') in allowed,'MODALITY_EVIDENCE_MISMATCH')
    ps=a.get('point_results')
    need(isinstance(ps,list) and len(ps)==len(f['reference']) and all(x in ('MET','PARTIAL','NOT_MET','UNASSESSED') for x in ps),'POINT_RESULTS')
    # These are supplied judgments, never inferred from exact string matching.
def feedback(f,a):
    return {'fixture_id':f['fixture_id'],'evidence_kind':a['evidence_kind'],'points':[{'reference':p,'review':v,'next_action':'复习这一要点并重新表达' if v in ('PARTIAL','NOT_MET') else '等待评价' if v=='UNASSESSED' else '保留正确表达'} for p,v in zip(f['reference'],a['point_results'])],'boundary':f['boundary'],'qualification':'NONE','note':'参考要点不是唯一正确措辞；评价由人工或自评输入，未验证观察凭据的真实性。'}
def record(cat,ledger,a):
    derive(cat,ledger)
    f=cat[a['fixture_id']];validate(f,a)
    for old in ledger['attempts']:
        if old['attempt_id']==a['attempt_id']:
            need(old==a,'CONFLICTING_ATTEMPT_ID');return ledger,feedback(f,a)
    new=dict(ledger,attempts=ledger['attempts']+[a])
    derive(cat,new)
    return new,feedback(f,a)
def recommend(cat,ledger,day,task=None,modality=None,limit=8):
    need(type(day) is int and day>=0 and 1<=limit<=139,'RECOMMEND_ARGUMENTS')
    need(not ledger['attempts'] or day>=ledger['attempts'][-1]['day'],'DAY_REGRESSION')
    states=derive(cat,ledger);rows=[]
    for i,f in cat.items():
        if task is not None and f['task_ordinal']!=task:continue
        if modality and f['modality']!=modality:continue
        s=states.get(i,empty_state())
        if s['due_day'] is not None and s['due_day']>day:continue
        priority=0 if s['status']=='NEEDS_REVIEW' else 1 if s['due_day'] is not None else 2
        rows.append((priority,s['due_day'] if s['due_day'] is not None else day,f['task_ordinal'],f['descriptor_ordinal'],i,s))
    # Prioritize corrections and due review. No fabricated prerequisite graph.
    rows.sort()
    return [{'fixture_id':i,'task':cat[i]['task_ordinal'],'modality':cat[i]['modality'],'title':cat[i]['title'],'reason':('REMEDIATE','DUE_REVIEW','DIAGNOSTIC_FIRST_ATTEMPT')[p],'due_day':s['due_day'],'focus_points':[cat[i]['reference'][j] for j in s['last_missing']]} for p,_,_,_,i,s in rows[:limit]]
def summary(cat,ledger):
    st=derive(cat,ledger);out={}
    for mode in MODES:
        ids=[i for i,f in cat.items() if f['modality']==mode]
        out[mode]={'available':len(ids),'reviewed_practice':sum(i in st for i in ids),'all_points_last_review':sum(st.get(i,{}).get('status')=='PRACTICED_ALL_POINTS' for i in ids),'needs_review':sum(st.get(i,{}).get('status')=='NEEDS_REVIEW' for i in ids)}
    return {'modalities':out,'observed_reviewed_attempts':sum(s['attempt_count'] for s in st.values()),'simulated_attempts':sum(a['evidence_kind']=='SIMULATED_TEST' for a in ledger['attempts']),'qualification':'NONE'}
def fixture_view(f,facilitator=False):
    if facilitator:return dict(f,view='FACILITATOR',note='参考要点需按语义评价，不是唯一正确措辞。')
    # Do not expose reference, source summaries or listening script to a learner before assessment.
    out={k:f[k] for k in ('fixture_id','task_ordinal','descriptor_ordinal','descriptor_sha256','modality','title','prompt','evaluation_type')}
    out['materials']=[] if f['modality']=='LISTEN' else f['materials']
    out['reference_point_count']=len(f['reference'])
    out['note']='请由施测者朗读或播放实际音频。' if f['modality']=='LISTEN' else '按提示实际完成练习。'
    return out
def selftest(cat):
    tests=[]
    def ck(name,ok):need(ok,name);tests.append(name)
    def attempt(f,aid,day,results,sim=True):
        return {'attempt_id':aid,'fixture_id':f['fixture_id'],'descriptor_sha256':f['descriptor_sha256'],'day':day,'evidence_kind':'SIMULATED_TEST' if sim else 'OBSERVED_PRACTICE','reviewer_role':'SIMULATED_TEST' if sim else 'SELF_REVIEWER','evidence_ref':'TEST_ONLY_NOT_REAL_LEARNER','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':results}
    ledger=fresh()
    # 139 synthetic assessments exercise the actual reference-point shapes; never update real state.
    for j,f in enumerate(cat.values()):
        a=attempt(f,'SIM.'+str(j),0,['MET']*len(f['reference']))
        ledger,fb=record(cat,ledger,a);need(len(fb['points'])==len(f['reference']),'POINT_FEEDBACK')
    ck('all_139_fixture_feedback',len(ledger['attempts'])==139)
    ck('simulation_isolation',summary(cat,ledger)['observed_reviewed_attempts']==0 and not derive(cat,ledger))
    ck('all_30_task_paths',all(recommend(cat,fresh(),0,task=n) for n in range(1,31)))
    ck('all_4_modality_filters',all(recommend(cat,fresh(),0,modality=m) for m in MODES))
    ck('learner_facilitator_separation',all('reference' not in fixture_view(f) and 'textbook_refs' not in fixture_view(f) and (f['modality']!='LISTEN' or not fixture_view(f)['materials']) and fixture_view(f,True)['reference']==f['reference'] for f in cat.values()))
    f=next(x for x in cat.values() if x['modality']=='LISTEN')
    def rejected(name,a,l=fresh()):
        try:record(cat,l,a)
        except ValueError as e:ck(name,str(e)==name)
        else:raise AssertionError(name)
    base=attempt(f,'TEST.1',0,['NOT_MET']+['MET']*(len(f['reference'])-1),False)
    rejected('MODALITY_EVIDENCE_MISMATCH',dict(base,delivery='READ_TEXT'))
    rejected('ATTEMPT_BINDING',dict(base,descriptor_sha256='bad'))
    rejected('POINT_RESULTS',dict(base,point_results=[]))
    rejected('SIMULATION_ISOLATION',dict(base,reviewer_role='SIMULATED_TEST'))
    rejected('EVIDENCE_REF_REQUIRED',dict(base,evidence_ref=''))
    # Test the observed branch on an isolated, explicitly synthetic ledger, not stored user state.
    l,fb=record(cat,fresh(),base)
    ck('remediation_feedback',fb['points'][0]['review']=='NOT_MET' and len(recommend(cat,l,0,task=f['task_ordinal'],modality='LISTEN'))==0)
    ck('due_remediation',recommend(cat,l,1)[0]['fixture_id']==f['fixture_id'] and recommend(cat,l,1)[0]['focus_points']==[f['reference'][0]])
    full=attempt(f,'TEST.2',1,['MET']*len(f['reference']),False)
    l,_=record(cat,l,full);ck('first_success_due',derive(cat,l)[f['fixture_id']]['due_day']==4)
    early=attempt(f,'TEST.EARLY',1,['MET']*len(f['reference']),False)
    l,_=record(cat,l,early);ck('early_repeat_no_streak_inflation',derive(cat,l)[f['fixture_id']]['streak']==1 and derive(cat,l)[f['fixture_id']]['due_day']==4)
    again=attempt(f,'TEST.3',4,['MET']*len(f['reference']),False)
    l,_=record(cat,l,again);ck('second_success_due',derive(cat,l)[f['fixture_id']]['due_day']==11)
    before=content_hash(l);l,_=record(cat,l,again);ck('idempotent_attempt',content_hash(l)==before)
    rejected('CONFLICTING_ATTEMPT_ID',dict(again,point_results=['PARTIAL']*len(f['reference'])),l)
    rejected('DAY_REGRESSION',attempt(f,'TEST.4',3,['MET']*len(f['reference']),False),l)
    unassessed=attempt(f,'TEST.5',5,['UNASSESSED']*len(f['reference']),False)
    l2,_=record(cat,l,unassessed);ck('unassessed_no_progress',derive(cat,l2)==derive(cat,l))
    ck('no_qualification',summary(cat,l2)['qualification']=='NONE')
    return {'status':'PASS_SIMULATED_LEARNING_LOOP','tests':tests,'fixtures':139,'tasks':30,'simulated_fixture_feedback_count':139,'real_learner_attempts':0,'observed_branch_test_only':True,'qualification':'NONE'}
def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=P);p.add_argument('secondary',type=P);p.add_argument('closure',type=P);p.add_argument('command',choices=['selftest','recommend','fixture','record','summary']);p.add_argument('--state',type=P);p.add_argument('--day',type=int,default=0);p.add_argument('--task',type=int);p.add_argument('--modality',choices=MODES);p.add_argument('--fixture');p.add_argument('--facilitator',action='store_true');p.add_argument('--attempt',type=P);p.add_argument('--limit',type=int,default=8);a=p.parse_args()
    cat=load_catalog(a.root,a.secondary,a.closure)
    ledger=read(a.state) if a.state and a.state.exists() else fresh()
    if a.command=='selftest':out=selftest(cat)
    elif a.command=='summary':out=summary(cat,ledger)
    elif a.command=='recommend':out=recommend(cat,ledger,a.day,a.task,a.modality,a.limit)
    elif a.command=='fixture':
        out=fixture_view(cat[a.fixture],a.facilitator)
    else:
        need(a.state is not None and a.attempt is not None,'STATE_AND_ATTEMPT_REQUIRED')
        updated,out=record(cat,ledger,read(a.attempt))
        # Single-user CLI; atomic replacement, not multiwriter concurrency.
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.state.parent,delete=False) as f:
            json.dump(updated,f,ensure_ascii=False,indent=2);f.write('\n');name=f.name
        os.replace(name,a.state)
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
