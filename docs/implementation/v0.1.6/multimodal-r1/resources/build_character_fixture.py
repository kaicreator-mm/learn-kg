"""Project-authored transport fixture, NOT a stroke-order model or learner trace."""
import hashlib,json,pathlib,sys
P=pathlib.Path
HERE=P(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"validation"))
from modality_contract import digest,valid
def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def build():
    knowledge=json.loads((ROOT/"knowledge/skill-knowledge.json").read_text(encoding="utf-8"))
    design={x["id"]:x for x in knowledge["records"]}
    stroke=design["MM02.CHARACTER.L3_STROKE"]
    trace={"points":[{"x":0,"y":0,"t_ms":1,"stroke":0},{"x":1,"y":0,"t_ms":2,"stroke":0},{"x":0,"y":1,"t_ms":3,"stroke":1},{"x":1,"y":1,"t_ms":4,"stroke":1}]}
    scope={"origin":"PROJECT_AUTHORED_ENGINEERING_FIXTURE","purpose":"INTERNAL_RESEARCH","content":"arbitrary geometric transport points; no character or normative stroke order represented","permissions":"project-authored synthetic fixture for internal engineering research only","learner_effect":"NOT_TESTED"}
    raw=(json.dumps(trace,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    (HERE/"synthetic-trace.json").write_bytes(raw)
    ident={"asset_id":"MM03.TRACE.TRANSPORT.R1","sha256":hashlib.sha256(raw).hexdigest()}
    m=dict(identity=ident,target={"source_ref":stroke["method_ref"]},goal=stroke["goal"],role="SUPPORT",origin="ENGINEERING_FIXTURE",modality="STROKE_TRACE",locator="repo:resources/synthetic-trace.json",pcm=None,source_script_sha256=None,generation_result_sha256=None,content_evidence_sha256=digest(scope),observed_transcript_sha256=None,voice=[],provider="PROJECT_ORIGINAL",surface="MM03_ENGINEERING_FIXTURE",model="NOT_APPLICABLE",provenance_sha256=digest(scope),availability="AVAILABLE",technical="PASS",content="PASS_SCOPED",phonetics="NOT_APPLICABLE",rights="PASS_SCOPED",admission="ADMITTED_SCOPED")
    a={k:m[k] for k in ("identity","target","goal","role","provenance_sha256","content_evidence_sha256")}
    a.update(media_sha256=digest(m),purpose="INTERNAL_RESEARCH",rights_evidence_sha256=digest(scope),decision="ADMITTED_SCOPED")
    b={k:m[k] for k in ("target","goal","role")};b.update(construct="STROKE_ORDER",stimulus=ident,response_modality="STROKE_TRACE",purpose="INTERNAL_RESEARCH",prior_exact_eligible=False)
    valid("media",m);valid("admission",a);valid("task_binding",b)
    static=[]
    for k in ("MM02.CHARACTER.L2_FORM","MM02.CHARACTER.L3_FORM"):
        r=design[k]
        static.append({"knowledge_id":k,"goal":r["goal"],"source_row":r["copybook_row"],"media":"HOLD_NO_ADMITTED_IMAGE","boundary":"source glyph identity only; static image cannot prove stroke order"})
    put(ROOT/"tasks/character-resource-candidates.json",{"schema":"learn-kg-v016-mm03-character-candidates-1","static_glyph_sources":static,"trace_fixture":{"knowledge_id":stroke["id"],"scope":scope,"media":m,"admission":a,"binding":b},"real_handwriting":"HOLD","normative_stroke_order":"HOLD","learner_effect":"NOT_TESTED","actual_audio_admitted":0})
if __name__=="__main__":build()
