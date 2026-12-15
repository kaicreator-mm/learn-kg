"""Focused actual source and published knowledge validation, no old experiments."""
import argparse,json,pathlib,sys,collections
from build_knowledge import build, dump, HERE
sys.path.insert(0,str(HERE.parent/"validation"))
from modality_contract import valid, MATRIX
def verify(archive, data):
    expected=build(archive)
    assert data==expected,"published knowledge differs from exact source regeneration"
    records=data["records"]
    assert data["count"]==len(records)==len({r["id"] for r in records})==32
    assert data["groups"]=={"listening":6,"speaking":6,"reading":6,"writing":6,"phonetics":5,"character":3}
    for r in records:
        valid("source_ref",r["goal"]);valid("source_ref",r["method_ref"])
        assert r["construct"] in MATRIX and r["learner_effect"]=="NOT_TESTED" and r["qualification"]=="DESIGN_ONLY" and r["official"]=="NONE"
        assert r["sources"][0]["ref"]==r["goal"]
        for ref in r["sources"]:
            valid("source_ref",ref["ref"])
            assert ref["source_sha256"]==data["sources"][ref["source"]]["sha256"] and len(ref["record_sha256"])==64
        if "authored_method" in r:assert r["authored_method"]["ref"]==r["method_ref"]
        else:assert any(s["ref"]==r["method_ref"] for s in r["sources"])
        if "positive_case_ref" in r:
            for k in ("positive_case_ref","negative_case_ref"):assert any(s["ref"]==r[k] for s in r["sources"])
        if r["group"]=="phonetics":
            assert r["availability"]=="HOLD_AUDIO_OR_PHONETIC_WITNESS"
            assert all(any(s["ref"]==x["ref"] for s in r["sources"]) for x in r["lexical_readings"])
        if r["group"]=="character":
            assert r["copybook_row"]["source_sha256"]==data["sources"][r["copybook_row"]["source"]]["sha256"]
            assert r["availability"] in ("SOURCE_GLYPH_ONLY","HOLD_STROKE_SOURCE")
        if r["group"]=="listening":assert r["availability"]==("PRIOR_RESTRICTED_L3" if r["level"]==3 else "HOLD_AUDIO")
    assert not any(r["group"]=="writing" and r["level"]==1 for r in records)
    assert any(x["id"]=="GAP.L1.WRITING" and x["status"]=="HOLD" for x in data["gaps"])
    assert any(r["construct"]=="OPEN_WRITING" and r["availability"]=="HOLD_OPEN_SCORER" for r in records)
    assert data["media_admitted"]==0 and data["learner_effect"]=="NOT_TESTED"
    return {"records":len(records),"groups":data["groups"],"inherited_case_triples":sum("positive_case_ref" in r for r in records),"source_files":len(data["sources"]),"explicit_gaps":len(data["gaps"]),"media_admitted":0,"qualification":data["qualification"]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=pathlib.Path);a=p.parse_args()
    data=json.loads((HERE/"skill-knowledge.json").read_text(encoding="utf-8"))
    result=verify(a.archive,data)
    print("MM02_VERIFY_PASS",json.dumps(result,ensure_ascii=False,sort_keys=True))
