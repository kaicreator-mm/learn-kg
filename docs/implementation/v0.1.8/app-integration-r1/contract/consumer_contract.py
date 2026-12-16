"""AP01 public consumer contract R2. Pure validation; no grading or session authority."""
import copy,hashlib,json,re
VERSION="0.1.8"
SCOPE="INTERNAL_RESEARCH_ENGINEERING_ONLY"
PREDECESSOR="7f0ca97937d6d1a3b25131bd6af47a5a13772715"
TREE="6447c5c2a8a2a933f4c106c49c0407b25f2daed5"
VIEWS=("ADOPTED","ROLLBACK")
ROLES=("SUPPORT","INDEPENDENT")
CONSTRUCTS=("CHARACTER_FORM","STROKE_ORDER","LISTENING","PRONUNCIATION","PHONETIC_CONTRAST","READING","SPEAKING","CONTROLLED_WRITING","OPEN_WRITING")
MAX_REQUEST=32768
MAX_PAYLOAD=8*1024*1024
class ContractError(ValueError):pass
def require(ok,message):
    if not ok:raise ContractError(message)
def fields(x,required,optional=()):
    require(type(x) is dict and set(required)<=set(x)<=set(required)|set(optional),"invalid fields")
    return x
def text(x,max_len=512):
    require(type(x) is str and 0<len(x)<=max_len and not any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in x),"invalid text")
    return x
def ident(x):
    require(type(x) is str and re.fullmatch(r"[A-Za-z0-9._:-]{1,128}",x) is not None,"invalid identity")
    return x
def hexid(x,n=64):
    require(type(x) is str and re.fullmatch("[0-9a-f]{"+str(n)+"}",x) is not None,"invalid digest")
    return x
def integer(x,lo=0,hi=2**31-1):
    require(type(x) is int and lo<=x<=hi,"invalid integer")
    return x
def enum(x,choices):
    require(type(x) is str and x in choices,"invalid enum")
    return x
def _pairs(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate key");out[k]=v
    return out
def _walk(x,depth=0):
    require(depth<=16,"JSON nesting")
    if isinstance(x,dict):
        require(len(x)<=128,"object size")
        for k,v in x.items():text(k);_walk(v,depth+1)
    elif isinstance(x,list):
        require(len(x)<=256,"array size")
        for v in x:_walk(v,depth+1)
    elif type(x) is str:
        require(len(x)<=MAX_REQUEST and not any(0xd800<=ord(c)<=0xdfff for c in x),"invalid string")
    else:require(x is None or type(x) in (int,bool),"unsupported JSON scalar")
def decode(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_REQUEST,"request size")
    def bad(_):raise ContractError("non-integer JSON number")
    try:
        x=json.loads(raw.decode("utf-8"),object_pairs_hook=_pairs,parse_constant=bad,parse_float=bad)
        _walk(x)
        return x
    except (ValueError,UnicodeError,RecursionError) as e:raise ContractError("invalid JSON") from e
def canonical(x):
    try:return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    except (ValueError,TypeError,UnicodeError) as e:raise ContractError("invalid canonical value") from e
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def typed_ref(x):
    fields(x,("package_id","version","owner","kind","stable_id"))
    for v in x.values():text(v)
    return copy.deepcopy(x)
def version_binding(x):
    fields(x,("version","predecessor","view","candidate_sha256","state_sha256"))
    require(x["version"]==VERSION and x["predecessor"]==PREDECESSOR,"wrong version source")
    enum(x["view"],VIEWS);hexid(x["state_sha256"])
    if x["view"]=="ADOPTED":hexid(x["candidate_sha256"])
    else:require(x["candidate_sha256"] is None,"rollback candidate")
    return copy.deepcopy(x)
def session_binding(x):
    fields(x,("session_id","generation","version_binding"))
    ident(x["session_id"]);integer(x["generation"],1);version_binding(x["version_binding"])
    return copy.deepcopy(x)
def route(x):
    fields(x,("record_id","goal","role"))
    ident(x["record_id"]);typed_ref(x["goal"]);enum(x["role"],ROLES)
    return copy.deepcopy(x)
def target(x):
    require(type(x) is dict,"invalid target")
    if x.get("kind")=="PRIOR_TASK":
        fields(x,("kind","task_ref"));typed_ref(x["task_ref"])
    elif x.get("kind")=="AUDIO":
        fields(x,("kind","case_ref","asset_id","asset_sha256"));typed_ref(x["case_ref"]);ident(x["asset_id"]);hexid(x["asset_sha256"])
    else:raise ContractError("invalid target kind")
    return copy.deepcopy(x)
def presentation(x):
    fields(x,("presentation_id","route","target"))
    ident(x["presentation_id"]);route(x["route"]);target(x["target"])
    return copy.deepcopy(x)
def ticket(x):
    fields(x,("session","request_id","presentation","delivery_id","payload_sha256","payload_bytes","encoding","format"))
    session_binding(x["session"]);ident(x["request_id"]);presentation(x["presentation"]);ident(x["delivery_id"])
    hexid(x["payload_sha256"]);integer(x["payload_bytes"],1,MAX_PAYLOAD);enum(x["encoding"],("UTF8_TEXT","PCM_S16LE"))
    if x["encoding"]=="UTF8_TEXT":
        require(x["format"] is None and x["presentation"]["target"]["kind"]=="PRIOR_TASK","text format/target mismatch")
    else:
        require(x["presentation"]["target"]["kind"]=="AUDIO","audio target mismatch")
        fmt=fields(x["format"],("sample_rate","channels","sample_bits","frames"))
        integer(fmt["sample_rate"],8000,192000);integer(fmt["channels"],1,8);require(type(fmt["sample_bits"]) is int and fmt["sample_bits"]==16,"PCM sample width");integer(fmt["frames"],1,MAX_PAYLOAD)
        require(fmt["frames"]*fmt["channels"]*2==x["payload_bytes"],"PCM length mismatch")
    return copy.deepcopy(x)
def query(x):
    fields(x,(),("level","construct","ref","record_id"))
    if "level" in x:integer(x["level"],1,9)
    if "construct" in x:enum(x["construct"],CONSTRUCTS)
    if "ref" in x:typed_ref(x["ref"])
    if "record_id" in x:ident(x["record_id"])
    return copy.deepcopy(x)
def response_slots(x):
    require(type(x) is dict and 1<=len(x)<=32,"invalid response slots")
    for k,v in x.items():text(k,128);text(v,2048)
    return copy.deepcopy(x)
def command(x):
    # Transport capability lives in header, not command, and is never persisted.
    _walk(x)
    require(len(canonical(x))<=MAX_REQUEST,"request size")
    require(type(x) is dict,"invalid command")
    op=enum(x.get("op"),("QUERY","OPEN","PRESENT","OBSERVE","ACK","REFUSE","POLL","STOP","SWITCH","CLOSE"))
    keys={"QUERY":("query",),"OPEN":("view",),"PRESENT":("session","route"),
      "OBSERVE":("session","presentation","response"),"ACK":("session","ticket"),
      "REFUSE":("session","ticket"),"POLL":("session","target_request_id"),
      "STOP":("session",),"SWITCH":("session","view"),"CLOSE":("session",)}
    fields(x,("op","request_id",*keys[op]))
    ident(x["request_id"])
    if "session" in x:session_binding(x["session"])
    if "view" in x:enum(x["view"],VIEWS)
    if op=="QUERY":query(x["query"])
    if op=="PRESENT":route(x["route"])
    if op=="OBSERVE":presentation(x["presentation"]);response_slots(x["response"])
    if op in ("ACK","REFUSE"):
        t=ticket(x["ticket"]);require(canonical(t["session"])==canonical(x["session"]),"ticket session mismatch")
    if op=="POLL":ident(x["target_request_id"])
    return copy.deepcopy(x)
def match_session(command_session,current):
    session_binding(command_session);session_binding(current)
    require(canonical(command_session)==canonical(current),"stale session/version/generation")
def match_route(requested,catalog_row,selected):
    route(requested);version_binding(selected)
    require(requested["record_id"]==catalog_row["id"] and canonical(requested["goal"])==canonical(catalog_row["goal"]),"exact source identity mismatch")
    cap=catalog_row["runtime_route"]
    if cap["status"]=="HOLD":return "HOLD"
    if cap["status"]=="EXACT_PRIOR_ENGINEERING_SUPPORT":return "READY" if requested["role"]==cap["role"] else "HOLD"
    if cap["status"]=="SCOPED_ADOPTED_RESEARCH_TRANSPORT":
        if selected["view"]=="ROLLBACK":return "HOLD"
        require(selected["candidate_sha256"]==cap["candidate_sha256"],"candidate route mismatch")
        return "READY" if requested["role"] in cap["roles"] else "HOLD"
    raise ContractError("unknown capability status")
def match_presentation(received,issued):
    presentation(received);presentation(issued)
    require(canonical(received)==canonical(issued),"stale or mismatched presentation")
def match_ticket(received,pending):
    ticket(received);ticket(pending)
    require(canonical(received)==canonical(pending),"stale or mismatched delivery")
def verified_payload(t,raw):
    ticket(t);require(type(raw) is bytes and len(raw)==t["payload_bytes"] and hashlib.sha256(raw).hexdigest()==t["payload_sha256"],"payload mismatch")
    if t["encoding"]=="UTF8_TEXT":
        try:raw.decode("utf-8")
        except UnicodeError as e:raise ContractError("invalid text payload") from e
    return raw
# Explicit output builders; do not forward entire source dictionaries.
def refusal(reason,status="REJECTED"):
    enum(status,("REJECTED","HOLD","STOP","INTERRUPTED"));ident(reason)
    return dict(status=status,reason=reason,scope=SCOPE,learner_effect="NOT_TESTED",independent_credit=False)
def public_legacy_result(raw):
    keys=("scope","evaluation","outcome","observation_sha256","projection","projection_sha256","decision","reason","decision_sha256","independent_credit","no_action","learner_effect")
    fields(raw,keys)
    require(raw["scope"]=="EXACT_PRIOR_ENGINEERING_SUPPORT" and raw["independent_credit"] is False and raw["learner_effect"]=="NOT_TESTED" and raw["no_action"] is True,"unsupported legacy result")
    for k in ("observation_sha256","projection_sha256","decision_sha256"):hexid(raw[k])
    for k in ("evaluation","outcome","projection","decision","reason"):ident(raw[k])
    return {k:raw[k] for k in keys}
