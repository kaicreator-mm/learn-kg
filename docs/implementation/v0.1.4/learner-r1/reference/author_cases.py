"""Independent finite hand-annotated trajectory authoring; never imports a consumer.
Only static frozen task/rubric records and LM01 structural contracts are used.
Annotation labels and expected checkpoint vectors are explicit, not evaluated
from the input by a learner reducer. Assembly is serialization/bookkeeping.
"""
from pathlib import Path
import copy,json,sys,collections
ROOT=Path(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.3/curriculum-r1"
sys.path.insert(0,str(ROOT/"validation"))
import learner_contract as c
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"reference"
OUT.mkdir(parents=True,exist_ok=True)
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def read(p):return c.strict_json(p.read_bytes())
def write(n,rs):(OUT/n).write_bytes(b"".join(c.canonical(x)+b"\n" for x in rs))
B={x["family_id"]:x for x in rows(ROOT/"content/bindings.jsonl")}
T={x["stable_id"]:x for x in rows(PRIOR/"content/tasks.jsonl")}
R={x["stable_id"]:x for x in rows(PRIOR/"content/rubrics.jsonl")}
H={x["task_ref"]["stable_id"]:x for x in rows(ROOT/"content/hypotheses.jsonl")}
S={x["family_id"]:x for x in read(PRIOR/"scope/coverage-scope.json")["rows"] if x["selected"]}
P=read(ROOT/"common/policy.json")
F=["CT.FAM.L1.FORM","CT.FAM.L1.GRAMMAR","CT.FAM.L2.WRITE","CT.FAM.L3.READ","CT.FAM.L4.GRAMMAR","CT.FAM.L5.READ","CT.FAM.L6.GRAMMAR"]
C,I,A="CORRECT","INCORRECT","PARTIAL"
N,RPT,U,NA="NOVEL_DECLARED","PREVIOUS_OR_REPEATED","UNKNOWN","NOT_APPLICABLE"
EVAL,HOLD,REJ="EVALUATED","HOLD","REJECT_INVALID_INPUT"
Q={"rights":"HOLD","learner_effect":"NOT_TESTED","official":"NONE"}
CASES=[];STEPS=[];NAs=[]
def counts(cip):return dict(zip((C,I,A),cip))
def task(f,role):return T[f+"."+role]
def rubric(t):return R[t["rubric_ref"]["stable_id"]]
def rule(t):return next(x for x in rubric(t)["rules"] if x["task_ref"]==c.own(t) and x["role"]==t["role"])
def context(t):return dict(audience="ADULT",goal_mode=S[t["family_id"]]["conditions"][0]["value"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
def attempt(f,subject,id,when,role,outcome,novelty,support="INDEPENDENT",prior="NONE_REPORTED",available=None,variant=None):
    t=task(f,role);rr=rule(t)
    vals={x["slot_id"]:x["accepted"][0] for x in rr["slots"]}
    wrongs=set()
    if outcome==I:wrongs=set(vals)
    elif outcome==A:
        assert rr["partial_allowed"] and len(vals)>1
        # Choose the exact registered hypothesis slot on independent core paths.
        wrongs={H[t["stable_id"]]["slot_id"]} if t["stable_id"] in H else {rr["slots"][0]["slot_id"]}
    for x in rr["slots"]:
        if x["slot_id"] in wrongs:
            h=H.get(t["stable_id"])
            vals[x["slot_id"]]=h["known_wrong"] if h and h["slot_id"]==x["slot_id"] else x["known_wrong"][0]
    ctx=context(t);reason="bounded task and role observation";state=EVAL
    if variant=="missing_context":ctx.pop("audience");state=HOLD;reason="missing context"
    elif variant=="missing_slot":vals.pop(next(iter(vals)));state=HOLD;reason="missing response slots"
    elif variant=="extra_slot":vals["extra"]="x";state=REJ;reason="unexpected response slots"
    elif variant=="open_response":vals[next(iter(vals))]="UNRECOGNIZED_SYNTHETIC_VALUE";state=HOLD;reason="unrecognized or open response"
    elif variant=="support_role_unknown":state=HOLD;reason="support role requires assisted observation"
    req=dict(task_ref=c.own(t),response=vals,support_state=support,context=ctx)
    event=dict(event_id=id,subject_id=subject,kind="ATTEMPT",occurred_at=when,available_at=when if available is None else available,task_ref=c.own(t),request=req,prior_exposure=prior)
    ob=dict(task_ref=c.own(t),rubric_ref=c.own(rubric(t)),role=role,response_sha256=c.digest(vals),response_outcome=outcome if state==EVAL else U,support_state=support,evaluation_state=state,independent_credit=state==EVAL and outcome==C and support=="INDEPENDENT" and role!="SUPPORT",slots=[dict(slot_id=x["slot_id"],outcome=I if x["slot_id"] in wrongs else C,reason="explicit known wrong" if x["slot_id"] in wrongs else "bounded slot match") for x in rr["slots"]] if state==EVAL else [],reason=reason,source_refs=t["provenance"],learner_effect="NOT_TESTED")
    assert state!=EVAL or (outcome in (C,I,A))
    return event,dict(status=state,novelty=novelty,observation=ob,stimulus_sha256=c.digest(t["stimulus"]))
def exposure(f,subject,id,when,role,available=None):
    t=task(f,role)
    return dict(event_id=id,subject_id=subject,kind="EXPOSURE",occurred_at=when,available_at=when if available is None else available,task_ref=c.own(t)),dict(status="EXPOSURE",novelty=NA,observation=None,stimulus_sha256=c.digest(t["stimulus"]))
def unknown(f,subject,id,when):
    e,_=attempt(f,subject,id,when,"INDEPENDENT",C,N)
    e["task_ref"]=dict(e["task_ref"],stable_id="CT.FAM.UNKNOWN.TASK")
    e["request"]["task_ref"]=e["task_ref"]
    return e,dict(status=REJ,novelty=NA,stimulus_sha256=None,observation=dict(evaluation_state=REJ,response_outcome=U,independent_credit=False,reason="invalid response or task identity",learner_effect="NOT_TESTED"))
def unavailable(pair):
    e,a=pair
    return e,dict(a,status="NOT_AVAILABLE_AS_OF",novelty=NA,observation=None)
def trace(pair):
    e,a=pair;ob=a["observation"]
    return dict(event_id=e["event_id"],event_sha256=c.digest(e),occurred_at=e["occurred_at"],available_at=e["available_at"],declared_task_ref=e["task_ref"],kind=e["kind"],status=a["status"],stimulus_sha256=a["stimulus_sha256"],request_sha256=c.digest(e["request"]) if e["kind"]=="ATTEMPT" else None,observation_sha256=c.digest(ob) if ob is not None else None,observation=ob,declared_prior_exposure=e.get("prior_exposure"),novelty=a["novelty"])
def add(case,f,sub,pairs,deep=False):
    assert case not in {x["case_id"] for x in CASES}
    CASES.append(dict(case_id=case,family_id=f,subject_id=sub,deep_core=deep,events=[e for e,a in pairs]))
    return case
def step(case,id,f,sub,asof,selected,cip,klass,consistency,multi,cat,*,raw=None,duplicate=0,invalid=0,unattributed=0,delay=(),last=None,exposure_at=None,novel=(),transfer=(0,0,0),transfer_novel=(0,0,0),hyp=(),status="PROJECTED",tamper=None):
    # Each checkpoint explicitly declares counts, labels, temporal endpoints,
    # novelty set, transfer counts, delay pairs and hypothesis event IDs.
    # The static trace annotations are independent of any runtime result.
    q=dict(subject_id=sub,binding_ref=c.own(B[f]),as_of=asof,policy_ref=P["policy_ref"])
    tr=sorted([trace(p) for p in selected],key=lambda t:(t["occurred_at"],t["event_id"]))
    td={x["event_id"]:x for x in tr}
    if status=="REJECTED":
        expected=dict(status=status,**Q)
    else:
        sc=collections.Counter(t["status"] for t in tr)
        cc=collections.Counter((t["observation"]["support_state"],t["observation"]["role"],t["observation"]["response_outcome"]) for t in tr if t["status"]==EVAL)
        # Record enumerated outcome stimulus sets from explicit observation labels;
        # no inference from request contents or encounter ordering.
        stimuli={k:sorted({t["stimulus_sha256"] for t in tr if t["status"]==EVAL and t["observation"]["support_state"]=="INDEPENDENT" and t["observation"]["role"]!="SUPPORT" and t["observation"]["response_outcome"]==k}) for k in (C,I,A)}
        hs=[]
        for eid in hyp:
            t=td[eid];h=H[t["declared_task_ref"]["stable_id"]]
            hs.append(dict(event_id=eid,hypothesis_ref=c.own(h),task_ref=h["task_ref"],rubric_ref=h["rubric_ref"],slot_id=h["slot_id"],known_wrong=h["known_wrong"],causal_status=U,alternative_ids=[x["candidate_id"] for x in h["alternatives"]]))
        err="CANDIDATES_PRESENT" if hs else "UNKNOWN_NO_BOUND_HYPOTHESIS" if any(x[2] in (I,A) for x in cc) else "NO_KNOWN_WRONG_OBSERVATION"
        expected=dict(status=status,query=q,policy_sha256=c.digest(P),predecessor_sha=c.BASE,predecessor_manifest_sha256=c.BASE_MANIFEST,binding_sha256=c.digest(B[f]),trace=tr,audit=dict(duplicate=duplicate,invalid=invalid,unattributed_invalid=unattributed,hold=sc[HOLD],reject=sc[REJ],exposure=sc["EXPOSURE"],unavailable=sc["NOT_AVAILABLE_AS_OF"]),content_counts=[dict(support_state=k[0],role=k[1],outcome=k[2],count=v) for k,v in sorted(cc.items())],independent_counts=counts(cip),independent_credit=cip[0],evidence_class=klass,consistency=consistency,multi_stimulus=multi,independent_stimuli=stimuli,novel_correct_stimuli=sorted(c.digest(task(f,r)["stimulus"]) for r in novel),transfer_counts=counts(transfer),transfer_novel_counts=counts(transfer_novel),last_independent_at=last,age_seconds=None if last is None else asof-last,freshness="UNKNOWN" if last is None else "WITHIN_WINDOW" if asof-last<=604800 else "OUTSIDE_WINDOW",last_exposure_at=exposure_at,exposure_age_seconds=None if exposure_at is None else asof-exposure_at,delayed_status="OBSERVED" if delay else "NOT_OBSERVED",delayed=[dict(earlier_event_ids=list(a),later_event_id=b,elapsed_seconds=g,outcome=o) for a,b,g,o in delay],error_status=err,hypotheses=hs,measurement=dict(modality=B[f]["modality"],goal_ref=B[f]["goal_ref"],construct_key=B[f]["construct_key"],observed_independent_correct=cip[0],observed_independent_determinate=sum(cip),comparability="NOT_ESTABLISHED",unmeasured={k:"UNKNOWN_NOT_OBSERVED" for k in ("listening","speaking","handwriting","open_writing")}),**Q)
        # The contract requires a nonempty trace reason but does not prescribe LM04
        # wording. Supply a sentinel only to statically validate the full snapshot.
        temp=copy.deepcopy(expected)
        for t in temp["trace"]:t["reason"]="reference semantic assertion; runtime wording not prescribed"
        c.validate_snapshot(temp,P)
    original=next(x["events"] for x in CASES if x["case_id"]==case)
    actual=original if raw is None else [e for e,a in raw]
    STEPS.append(dict(case_id=case,step_id=case+"."+id,categories=cat,query=q,events=actual,expected=expected,operation="PROJECT_AND_EXPLAIN" if tamper is None else "PROJECT_AND_TAMPERED_EXPLAIN",tamper=tamper))
NO="NO_DETERMINATE_CONTENT";NI="NONINDEPENDENT_ONLY";ONE="INDEPENDENT_SINGLE";MANY="INDEPENDENT_MULTIPLE"
NONE="NO_INDEPENDENT";ALLC="ALL_CORRECT";ALLI="ALL_INCORRECT";MIX="MIXED_OR_PARTIAL"
NE="NOT_ESTABLISHED";YES="LIMITED_CONSISTENT_MULTI_STIMULUS"
for index,f in enumerate(F,1):
    core=index<=4;case="F%02d"%index;sub="SYNTHETIC."+case
    s=attempt(f,sub,"S",10,"SUPPORT",C,N,"ASSISTED")
    i=attempt(f,sub,"I",20,"INDEPENDENT",C,N)
    u=attempt(f,sub,"U",21,"INDEPENDENT",C,RPT,"UNKNOWN")
    r=attempt(f,sub,"R",22,"INDEPENDENT",C,RPT)
    t=attempt(f,sub,"T",30,"TRANSFER",C,N)
    w=attempt(f,sub,"W",86430,"TRANSFER",I,RPT)
    d=attempt(f,sub,"D",172830,"INDEPENDENT",C,RPT)
    h=attempt(f,sub,"H",259230,"INDEPENDENT",I,RPT)
    partial=attempt(f,sub,"P",345630,"INDEPENDENT",A,RPT) if index!=1 else None
    base=[s,i,u,r,t,w,d,h]+([partial] if partial else [])
    add(case,f,sub,base,core)
    step(case,"cold",f,sub,0,[],(0,0,0),NO,NONE,NE,["T01","T13"],raw=[])
    step(case,"support",f,sub,10,[s],(0,0,0),NI,NONE,NE,["T03"],raw=[s],exposure_at=10)
    step(case,"first",f,sub,20,[s,i],(1,0,0),ONE,ALLC,NE,["T04","T14"],raw=[s,i],last=20,exposure_at=20,novel=["INDEPENDENT"])
    step(case,"unknown",f,sub,21,[s,i,u],(1,0,0),ONE,ALLC,NE,["T03"],raw=[s,i,u],last=20,exposure_at=21,novel=["INDEPENDENT"])
    step(case,"repeat",f,sub,22,[s,i,u,r],(2,0,0),MANY,ALLC,NE,["T05","T06"],raw=[s,i,i,u,r],duplicate=1,last=22,exposure_at=22,novel=["INDEPENDENT"])
    step(case,"transfer",f,sub,30,[s,i,u,r,t],(3,0,0),MANY,ALLC,YES,["T08","T09"],raw=[s,i,u,r,t],last=30,exposure_at=30,novel=["INDEPENDENT","TRANSFER"],transfer=(1,0,0),transfer_novel=(1,0,0))
    if core:
        step(case,"delay_wrong",f,sub,86430,[s,i,u,r,t,w],(3,1,0),MANY,MIX,NE,["T08","T09","T10"],raw=[s,i,u,r,t,w],last=86430,exposure_at=86430,novel=["INDEPENDENT","TRANSFER"],transfer=(1,1,0),transfer_novel=(1,0,0),delay=[(["T"],"W",86400,I)])
        step(case,"delay_correct",f,sub,172830,[s,i,u,r,t,w,d],(4,1,0),MANY,MIX,NE,["T10"],raw=[s,i,u,r,t,w,d],last=172830,exposure_at=172830,novel=["INDEPENDENT","TRANSFER"],transfer=(1,1,0),transfer_novel=(1,0,0),delay=[(["T"],"W",86400,I),(["W"],"D",86400,C)])
    ds=[(["T"],"W",86400,I),(["W"],"D",86400,C),(["D"],"H",86400,I)]
    step(case,"known_wrong",f,sub,259230,[s,i,u,r,t,w,d,h],(4,2,0),MANY,MIX,NE,["T04","T08","T12"],raw=[s,i,u,r,t,w,d,h],last=259230,exposure_at=259230,novel=["INDEPENDENT","TRANSFER"],transfer=(1,1,0),transfer_novel=(1,0,0),delay=ds,hyp=["H"] if core else [])
    if partial:
        step(case,"partial",f,sub,345630,base,(4,2,1),MANY,MIX,NE,["T04","T10","T12"],last=345630,exposure_at=345630,novel=["INDEPENDENT","TRANSFER"],transfer=(1,1,0),transfer_novel=(1,0,0),delay=ds+[(["H"],"P",86400,A)],hyp=["H","P"] if core else [])
    else:
        NAs.append(dict(case_id=case,family_id=f,category="T04/T10",condition="PARTIAL",rubric_ref=B[f]["rubric_ref"],rubric_sha256=B[f]["rubric_sha256"],roles=[dict(role=role,task_ref=c.own(task(f,role)),slots=task(f,role)["response_slots"],partial_allowed=rule(task(f,role))["partial_allowed"]) for role in ("SUPPORT","INDEPENDENT","TRANSFER")],reason="all three frozen rubric roles one slot and partial not permitted; no partial denominator"))
# First independent incorrect and partial are isolated from earlier outcomes.
# Use separate query inputs per checkpoint, no cross-construct pooling.
for index,f in enumerate(F,1):
    case="FIRST%02d"%index;sub="SYNTHETIC."+case
    wrong=attempt(f,sub,"W",1,"INDEPENDENT",I,N)
    partial=attempt(f,sub,"P",1,"INDEPENDENT",A,N) if index!=1 else None
    add(case,f,sub,[wrong]+([partial] if partial else []))
    step(case,"incorrect",f,sub,1,[wrong],(0,1,0),ONE,ALLI,NE,["T04","T12"],raw=[wrong],last=1,exposure_at=1,hyp=["W"] if index<=4 else [])
    if partial:
        step(case,"partial",f,sub,1,[partial],(0,0,1),ONE,MIX,NE,["T04","T12"],raw=[partial],last=1,exposure_at=1,hyp=["P"] if index<=4 else [])
# Boundary: known HOLD/REJECT conservatively retain identity; unresolved refusal
# cannot invent a stimulus; missing response and unrecognized response never score.
f=F[0];sub="SYNTHETIC.REFUSAL";case="B01"
h=attempt(f,sub,"H",1,"INDEPENDENT",C,N,variant="missing_context")
r=attempt(f,sub,"R",2,"INDEPENDENT",C,RPT,variant="extra_slot")
m=attempt(f,sub,"M",3,"INDEPENDENT",C,RPT,variant="missing_slot")
o=attempt(f,sub,"O",4,"INDEPENDENT",C,RPT,variant="open_response")
i=attempt(f,sub,"I",5,"INDEPENDENT",C,RPT)
s=attempt(f,sub,"S",6,"SUPPORT",C,N,support="UNKNOWN",variant="support_role_unknown")
x=unknown(f,sub,"X",7)
pairs=[h,r,m,o,i,s,x];add(case,f,sub,pairs)
step(case,"hold",f,sub,1,[h],(0,0,0),NO,NONE,NE,["T02","T06"],raw=[h],exposure_at=1)
step(case,"typed_refusal",f,sub,4,[h,r,m,o],(0,0,0),NO,NONE,NE,["T02","T12","T14"],raw=[h,r,m,o],exposure_at=4)
step(case,"repeat_after_refusal",f,sub,6,[h,r,m,o,i,s],(1,0,0),ONE,ALLC,NE,["T02","T03","T06"],raw=[h,r,m,o,i,s],last=5,exposure_at=6)
step(case,"unknown_identity",f,sub,7,pairs,(1,0,0),ONE,ALLC,NE,["T14"],last=5,exposure_at=6)
# Same-time exposure, delayed availability, declared EXPOSED and UNKNOWN,
# tie-aware delay grouping, exact freshness equality and beyond.
f=F[1];sub="SYNTHETIC.TIME";case="B02"
e=exposure(f,sub,"E",10,"INDEPENDENT",available=40)
i=attempt(f,sub,"I",10,"INDEPENDENT",C,N)
# At as_of 10 only I is visible; once E available, same occurrence time
# makes I's novelty UNKNOWN rather than fabricated earlier encounter.
ia=(i[0],dict(i[1],novelty=U))
j=attempt(f,sub,"J",10,"TRANSFER",I,U,prior="UNKNOWN")
k=attempt(f,sub,"K",10,"TRANSFER",C,U,prior="NONE_REPORTED")
l=attempt(f,sub,"L",86410,"INDEPENDENT",A,RPT)
m=attempt(f,sub,"M",86410,"TRANSFER",C,RPT,prior="EXPOSED")
pairs=[e,i,j,k,l,m];add(case,f,sub,pairs)
step(case,"before_availability",f,sub,10,[unavailable(e),i,j,k,unavailable(l),unavailable(m)],(2,1,0),MANY,MIX,NE,["T06","T11"],last=10,exposure_at=10,novel=["INDEPENDENT"],transfer=(1,1,0))
step(case,"after_availability",f,sub,40,[e,ia,j,k,unavailable(l),unavailable(m)],(2,1,0),MANY,MIX,NE,["T06","T11"],last=10,exposure_at=10,transfer=(1,1,0))
delay=[(["I","J","K"],"L",86400,A),(["I","J","K"],"M",86400,C)]
for id,asof,cats in [("delay_ties",86410,["T06","T10"]),("freshness_edge",691210,["T10","T11"]),("freshness_outside",691211,["T10","T11"])]:
    step(case,id,f,sub,asof,[e,ia,j,k,l,m],(3,1,1),MANY,MIX,NE,cats,last=86410,exposure_at=86410,transfer=(2,1,0),delay=delay,hyp=["L"])
# Whole-batch collisions including future conflicting and malformed rows,
# other subject and other binding isolation; exact duplicate in other binding.
f=F[2];sub="SYNTHETIC.COLLIDE";other="SYNTHETIC.OTHER";case="B03"
a=attempt(f,sub,"A",1,"INDEPENDENT",C,N)
conf=attempt(f,sub,"A",900000,"INDEPENDENT",I,N)
z=attempt(f,other,"A",1,"INDEPENDENT",I,N)
y=attempt(F[3],other,"B",2,"INDEPENDENT",C,N)
bad=copy.deepcopy(conf);bad[0]["available_at"]=True
add(case,f,sub,[a,conf,z,y,y])
step(case,"future_conflict",f,sub,1,[],(0,0,0),NO,NONE,NE,["T05","T11"],status="REJECTED")
step(case,"malformed_conflict",f,sub,1,[],(0,0,0),NO,NONE,NE,["T05","T11"],raw=[a,bad,z,y],status="REJECTED")
step(case,"other_subject_binding",f,other,2,[z],(0,1,0),ONE,ALLI,NE,["T04","T05","T07","T12"],last=1,exposure_at=1,hyp=["A"])
step(case,"other_binding",F[3],other,2,[y],(1,0,0),ONE,ALLC,NE,["T07","T13"],last=2,exposure_at=2,novel=["INDEPENDENT"],duplicate=1)
# Invalid time and request/envelope mismatch; isolated malformed unidentifiable.
f=F[3];sub="SYNTHETIC.INVALID";case="B04"
a=attempt(f,sub,"A",1,"INDEPENDENT",C,N)
b=attempt(f,sub,"B",2,"INDEPENDENT",C,N);b[0]["available_at"]=1
d=attempt(f,sub,"D",3,"INDEPENDENT",C,N);d[0]["occurred_at"]=True
q=attempt(f,sub,"Q",4,"INDEPENDENT",C,N);q[0]["request"]["task_ref"]=c.own(task(f,"TRANSFER"))
x=attempt(f,sub,"X",5,"INDEPENDENT",C,N);x[0]["subject_id"]="UNATTRIBUTABLE"
add(case,f,sub,[a,b,d,q,x])
step(case,"malformed",f,sub,5,[a],(1,0,0),ONE,ALLC,NE,["T07","T11","T14"],last=1,exposure_at=1,novel=["INDEPENDENT"],invalid=3,unattributed=1)
# Exact explain recomputation must reject a structurally valid but false
# snapshot and type-coerced credit; no expected wording for refusal reason.
f=F[0];sub="SYNTHETIC.TAMPER";case="B05"
a=attempt(f,sub,"A",1,"INDEPENDENT",C,N);add(case,f,sub,[a])
for id,tamper in [("forged_event_hash",dict(path="/trace/0/event_sha256",replacement="0"*64,expected_status="REJECTED")),("coerced_credit",dict(path="/independent_credit",replacement=True,expected_status="REJECTED")),("forged_observation_hash",dict(path="/trace/0/observation_sha256",replacement="0"*64,expected_status="REJECTED"))]:
    step(case,id,f,sub,1,[a],(1,0,0),ONE,ALLC,NE,["T14"],last=1,exposure_at=1,novel=["INDEPENDENT"],tamper=tamper)
# Delayed ATTEMPT availability: a prior occurrence is not evidence before
# its declared evaluation becomes available. Negative novel transfer is
# a real independent wrong observation, not a positive credit.
f=F[4];sub="SYNTHETIC.LATE";case="B06"
a=attempt(f,sub,"A",1,"INDEPENDENT",C,N,available=100)
b=attempt(f,sub,"B",2,"TRANSFER",I,N)
add(case,f,sub,[a,b])
step(case,"not_available",f,sub,2,[unavailable(a),b],(0,1,0),ONE,ALLI,NE,["T09","T11"],last=2,exposure_at=2,transfer=(0,1,0),transfer_novel=(0,1,0))
step(case,"later_available",f,sub,100,[a,b],(1,1,0),MANY,MIX,NE,["T09","T11"],last=2,exposure_at=2,novel=["INDEPENDENT"],transfer=(0,1,0),transfer_novel=(0,1,0))
# Independent task can have unknown support with determinate wrong/partial;
# prior exposure explicitly EXPOSED prevents novelty even on first transfer.
f=F[5];sub="SYNTHETIC.PRIOR";case="B07"
a=attempt(f,sub,"A",1,"INDEPENDENT",I,U,support="UNKNOWN",prior="UNKNOWN")
b=attempt(f,sub,"B",2,"INDEPENDENT",A,RPT,support="UNKNOWN")
d=attempt(f,sub,"D",3,"TRANSFER",C,RPT,prior="EXPOSED")
add(case,f,sub,[a,b,d])
step(case,"unknown_wrong_partial",f,sub,2,[a,b],(0,0,0),NI,NONE,NE,["T03","T06"],raw=[a,b],exposure_at=2)
step(case,"declared_prior_exposure",f,sub,3,[a,b,d],(1,0,0),ONE,ALLC,NE,["T06","T09"],last=3,exposure_at=3,transfer=(1,0,0))
# N/A is category-specific, not a removable test after comparison.
NAs=[dict(n,category=category) for n in NAs for category in ("T04","T10")]
# The frozen contract permits unknown exact task refusal trace OR an
# unbound subject-wide invalid audit. Both have no invented observation,
# novelty, stimulus, evidence or selected-binding identity. Freeze both
# representations before comparison; no other alternative is permitted.
for st in STEPS:
    if st["step_id"]=="B01.unknown_identity":
        alt=copy.deepcopy(st["expected"])
        alt["trace"]=[t for t in alt["trace"] if t["event_id"]!="X"]
        alt["audit"]["reject"]-=1;alt["audit"]["invalid"]+=1
        st["allowed_expected_alternative"]=alt
        st["alternative_basis"]="LM01 README: unbound invalid task attributed to subject audit without fabricated binding; unknown exact task may have refusal trace. Both are exact and neither contributes evidence or exposure."
write("cases.jsonl",CASES);write("steps.jsonl",STEPS);write("not-applicable.jsonl",NAs)
print("AUTHORED",len(CASES),len(STEPS),"N/A",len(NAs))
