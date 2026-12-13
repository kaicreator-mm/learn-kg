"""Generate identity-only applicability ledger from verified frozen inputs.
No source prompts/answers copied; no candidate mapping promoted to an executable task.
Call after real Consumer restoration and canonical index export.
"""
import collections,hashlib,json,pathlib,sys,zipfile
def h(b):return hashlib.sha256(b).hexdigest()
def rh(x):return h(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())
def load(p):return json.loads(p.read_bytes())
def esc(s):return str(s).replace("~","~0").replace("/","~1")
def main(work,repo,out):
    old="2bad0870bfb2e2340519e4f5e04e2d5fbc485867"
    prior="09a425973996d3a42a4e63f45177b533b5d602c2"
    navpath="docs/implementation/v0.1.1/full-source/r5-b044/unified-navigation.json"
    h06path="knowledge/v0.1.0/chinese-core-semantics-v03/H06.jsonl"
    b13path="docs/implementation/v0.1.1/task-topic-b13/task-topic-evidence.json"
    routepath="docs/implementation/v0.1.1/full-source/r5-b042/l56-study-routes.json"
    navraw=(repo/navpath).read_bytes();nav=json.loads(navraw)
    h06raw=(work/"old-h06.jsonl").read_bytes();h06=[json.loads(x) for x in h06raw.splitlines()]
    b13raw=(work/"b13.json").read_bytes();b13=json.loads(b13raw)
    routeraw=(repo/routepath).read_bytes();routes=json.loads(routeraw)
    archive=work/"archive.zip";archivehash=h(archive.read_bytes())
    assert archivehash=="2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d"
    with zipfile.ZipFile(archive) as z:
        fraw=z.read("learning/fixtures.json");fixtures=json.loads(fraw)
        assert json.loads(z.read("canonical/"+b13path))==b13
    sources={
      "old_h06":{"commit":old,"path":h06path,"sha256":h(h06raw)},
      "b13":{"commit":old,"path":b13path,"sha256":h(b13raw)},
      "navigation":{"commit":prior,"path":navpath,"sha256":h(navraw)},
      "l56_routes":{"commit":prior,"path":routepath,"sha256":h(routeraw)},
      "archive_fixtures":{"archive_sha256":archivehash,"path":"learning/fixtures.json","sha256":h(fraw)}}
    idx=collections.defaultdict(list)
    for r in load(work/"canonical-index.json"):idx[r["stable_id"]].append(r)
    def candidates(sid,kind=None):
        return [r for r in idx.get(sid,[]) if kind is None or r["kind"]==kind]
    rows=[]
    def add(family,identity,source,locator,payload,disp,reason,**extra):
        rows.append(dict(family=family,origin_id=identity,source=source,locator=locator,origin_record_sha256=rh(payload),disposition=disp,reason=reason,**extra))
    # Legacy task content actually read. Same ID in restored target is only a candidate, never an automatic version rebind.
    byold={r["stable_id"]:r for r in h06}
    for i,r in enumerate(h06):
        if r["kind"]!="TaskSpec":continue
        objects=[byold[x["stable_id"]] for x in r["object_refs"] if x["stable_id"] in byold]
        oldlinks=[x for o in objects for k,v in o.items() if k.endswith("_refs") and isinstance(v,list) for x in v if isinstance(x,dict) and "stable_id" in x]
        refs=r["object_refs"]+r["observation_refs"]+[r["construct_ref"]]+oldlinks
        same=[dict(old_ref=x,current_same_id_candidates=candidates(x["stable_id"],x["kind"])) for x in refs]
        add("legacy_task_spec",r["stable_id"],"old_h06",f"line:{i+1}",r,"ADAPT","historical bounded reading/fill task; inspect candidate mappings, re-author and verify current semantic/role eligibility; no automatic version rebind",legacy_ref=dict(package_id="chinese",version="0.1.0-hsk-core-semantics-candidate-3",kind="TaskSpec",owner=r["owner"],stable_id=r["stable_id"]),same_id_candidates=candidates(r["stable_id"],"TaskSpec"),dependency_candidates=same)
    # Exact B13 task/topic overlap by actual raw source fields, not count alone.
    for level,data in b13["levels"].items():
        for i,r in enumerate(data["tasks"]):
            hits=[m for m in nav["members"].values() if str(m["level"])==level and m["raw"].get("task_title")==r["title"] and str(m["raw"].get("source_ordinal"))==str(r["source_ordinal"]) and str(m["raw"].get("pdf_page"))==str(r["pdf_page"])]
            assert len(hits)==1,(level,i,len(hits))
            sid=hits[0]["id"];assert sid in nav["tasks"]
            add("b13_task_category",sid,"b13",f"/levels/{level}/tasks/{i}",r,"REUSE","exact navigation/source category only, not an executable question",overlap={"family":"current_task","id":sid},current_candidates=candidates(sid,"SourceMembership"))
        for i,r in enumerate(data["topics"]):
            hits=[m for m in nav["members"].values() if str(m["level"])==level and m["raw"].get("topic_path")==r["path"] and str(m["raw"].get("pdf_page"))==str(r["pdf_page"])]
            assert len(hits)==1,(level,i,len(hits))
            sid=hits[0]["id"]
            add("b13_topic",sid,"b13",f"/levels/{level}/topics/{i}",r,"REUSE","source topic context only; no task-per-topic requirement",current_candidates=candidates(sid,"SourceMembership"))
        add("b13_ability",f"B13:level:{level}:ability","b13",f"/levels/{level}/ability",data["ability"],"REUSE","source ability description for scope navigation; not validated scoring construct")
    for sid,r in sorted(nav["tasks"].items()):
        assert sid==r["task_member_id"] and sid in nav["members"]
        add("current_task",sid,"navigation","/tasks/"+esc(sid),r,"REUSE","source navigation category with fixture IDs, not actual course task",level=r["level"],current_candidates=candidates(sid,"SourceMembership"))
    assert set(fixtures)==set(nav["fixtures"])
    for sid,r in sorted(fixtures.items()):
        n=nav["fixtures"][sid]
        assert r["fixture_id"]==sid and r["task_member_id"]==n["task_member_id"] and r["descriptor_sha256"]==n["descriptor_sha256"]
        modality=r["modality"];level=int(r["level"])
        text=modality in ("READ","WRITE") and not (modality=="WRITE" and level==1)
        add("ability_fixture",sid,"archive_fixtures","/"+esc(sid),r,"ADAPT" if text else "HOLD","bounded text input candidate; new tasks/rubrics require source and goal validation" if text else "media/live modality or L1 independent writing gap; not substituted by text",level=level,modality=modality,task_member_id=r["task_member_id"],descriptor_sha256=r["descriptor_sha256"],navigation_overlap={"source":"navigation","locator":"/fixtures/"+esc(sid),"hash":rh(n)},current_candidates=candidates(r["task_member_id"],"SourceMembership"))
        if level in (5,6):
            assert sid in routes["fixtures"] and len(r["reference"])==routes["fixtures"][sid]["review_point_count"]
            for i,x in enumerate(r["reference"]):
                add("review_point",f"{sid}:reference:{i}","archive_fixtures",f"/{esc(sid)}/reference/{i}",x,"ADAPT" if text else "HOLD","historical limited review point, not new scoring oracle; modality/construct and independence must be revalidated",overlap={"family":"ability_fixture","id":sid})
            assert r["review_actions"] and len(r["review_actions"])==len(r["reference"])
            add("feedback_check",sid,"archive_fixtures",f"/{esc(sid)}/review_actions",r["review_actions"],"REUSE","206 feedback-bearing fixture groups; design guidance only, not tested feedback strategy",action_count=len(r["review_actions"]),overlap={"family":"ability_fixture","id":sid},route_overlap={"source":"l56_routes","locator":"/fixtures/"+esc(sid),"hash":rh(routes["fixtures"][sid])})
    for sid,r in sorted(nav["grammar"].items()):
        for i,e in enumerate(r["exercise_ids"]):
            c=candidates(r["construction_id"],"Construction")
            add("grammar_exercise",e,"navigation",f"/grammar/{esc(sid)}/exercise_ids/{i}",e,"ADAPT" if any(x["status"]=="CANDIDATE" for x in c) else "HOLD","navigation exercise identity and construction mapping candidate only; full old prompt not asserted read; new source/semantic check required",member_id=sid,construction_candidates=c)
    for i,r in enumerate(nav["upper_exclusions"]):
        add("upper_exclusion",r["member_id"],"navigation",f"/upper_exclusions/{i}",r,"HOLD","historical unmapped/HOLD preserved",level=r["level"])
    expected=dict(legacy_task_spec=73,b13_task_category=54,b13_topic=189,b13_ability=3,current_task=136,ability_fixture=589,review_point=615,feedback_check=206,grammar_exercise=410,upper_exclusion=5)
    counts=collections.Counter(r["family"] for r in rows)
    assert counts==expected,(counts,expected)
    assert len({(r["family"],r["origin_id"]) for r in rows})==len(rows)
    assert sum(r.get("action_count",0) for r in rows if r["family"]=="feedback_check")==615
    out.mkdir(parents=True,exist_ok=True)
    raw="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
    (out/"applicability.jsonl").write_bytes(raw)
    summary=dict(counts=expected,total_identity_rows=len(rows),sources=sources,ledger_sha256=h(raw),disposition_counts={k:dict(collections.Counter(r["disposition"] for r in rows if r["family"]==k)) for k in expected},overlap_note="54 B13 categories matched to current 136 by raw title/source ordinal/page; 615 review points and 206 feedback-bearing fixture groups nested in 206 L5/6 fixtures, not additional questions; 410 grammar exercise IDs located in navigation only; historic 73 task mapping not semantic admission",rights="HOLD",qualification="INTAKE_ONLY",legacy_obligations="H01–H05 OPEN",actual_learner="NOT_TESTED")
    (out/"applicability-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print("LEDGER_PASS",len(rows),summary["disposition_counts"])
if __name__=="__main__":main(*(pathlib.Path(x) for x in sys.argv[1:]))
