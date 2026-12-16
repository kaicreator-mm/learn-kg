"""Bounded response DTO shared by AP02 and independent AP03 clients."""
import base64,binascii,copy
from consumer_contract import (SCOPE,MAX_PAYLOAD,ContractError,require,fields,ident,hexid,integer,enum,text,typed_ref,session_binding,presentation,ticket,verified_payload,public_legacy_result,CONSTRUCTS)
STATUSES=("CATALOG","OPENED","PENDING","DELIVERY","ACK_ACCEPTED","PRESENTED","OBSERVED","HOLD","REJECTED","STOP","CLOSED","INTERRUPTED")
def closure(x):
    fields(x,("connections_closed","canonical_mutations","persistent_sqlite"))
    require(type(x["connections_closed"]) is int and x["connections_closed"]==19 and type(x["canonical_mutations"]) is int and x["canonical_mutations"]==0 and x["persistent_sqlite"] is False,"invalid closure")
def public_audio_result(raw):
    fields(raw,("scope","content","independent_credit","prior_route","learner_effect","feedback","no_action"))
    require(raw["scope"]=="ENGINEERING_ONLY" and raw["independent_credit"] is False and raw["prior_route"]=="HOLD" and raw["learner_effect"]=="NOT_TESTED" and raw["no_action"] is True,"audio scope")
    enum(raw["feedback"],("REVIEW_ASKED_SLOTS","TRANSPORT_ONLY"))
    if raw["content"] is not None:
        x=fields(raw["content"],("outcome","slots"))
        enum(x["outcome"],("CORRECT","INCORRECT","UNKNOWN"))
        require(type(x["slots"]) is dict and len(x["slots"])<=32,"slot status shape")
        for k,v in x["slots"].items():text(k,128);enum(v,("CORRECT","INCORRECT","UNKNOWN"))
    return copy.deepcopy(raw)
def public_catalog_row(x):
    fields(x,("record_id","level","construct","goal","qualification","availability","route_status","roles"))
    ident(x["record_id"]);integer(x["level"],1,9);enum(x["construct"],CONSTRUCTS);typed_ref(x["goal"])
    ident(x["qualification"]);ident(x["availability"]);enum(x["route_status"],("READY","HOLD"))
    require(type(x["roles"]) is list and len(x["roles"])<=2 and len(set(x["roles"]))==len(x["roles"]),"roles")
    for r in x["roles"]:enum(r,("SUPPORT","INDEPENDENT"))
    require((x["route_status"]=="READY")==bool(x["roles"]),"route status")
    return copy.deepcopy(x)
def display_text(x):
    require(type(x) is str and 0<len(x)<=8192 and not any((ord(v)<32 and v not in "\n\r\t") or 0xd800<=ord(v)<=0xdfff for v in x),"invalid display text")
def offer(x):
    fields(x,("ticket","display","payload_b64"))
    t=ticket(x["ticket"])
    d=x["display"]
    if t["encoding"]=="UTF8_TEXT":
        fields(d,("prompt","response_slots","modality"))
        display_text(d["prompt"]);enum(d["modality"],("TEXT","KEYBOARD"))
        require(type(d["response_slots"]) is list and 1<=len(d["response_slots"])<=32,"slots")
        for k in d["response_slots"]:text(k,128)
    else:
        fields(d,("question",));display_text(d["question"])
    encoded=x["payload_b64"]
    require(type(encoded) is str and 0<len(encoded)<=4*((MAX_PAYLOAD+2)//3),"payload b64 size")
    try:raw=base64.b64decode(encoded,validate=True)
    except (ValueError,binascii.Error) as e:raise ContractError("invalid base64") from e
    verified_payload(t,raw)
    return raw
def response(x):
    fields(x,("request_id","status","reason","scope","learner_effect","independent_credit","data"))
    ident(x["request_id"]);s=enum(x["status"],STATUSES);ident(x["reason"])
    require(x["scope"]==SCOPE and x["learner_effect"]=="NOT_TESTED" and x["independent_credit"] is False,"result scope")
    d=x["data"]
    if s=="CATALOG":
        fields(d,("rows",));require(type(d["rows"]) is list and len(d["rows"])<=256,"catalog size")
        for row in d["rows"]:public_catalog_row(row)
    elif s=="OPENED":
        fields(d,("session",),("previous_closure",));session_binding(d["session"])
        if "previous_closure" in d:closure(d["previous_closure"])
    elif s=="DELIVERY":offer(d)
    elif s=="PRESENTED":
        fields(d,("presentation","delivery_id","payload_sha256","exposure_count"))
        presentation(d["presentation"]);ident(d["delivery_id"]);hexid(d["payload_sha256"]);integer(d["exposure_count"])
    elif s=="OBSERVED":
        fields(d,("presentation","result"));presentation(d["presentation"])
        if d["presentation"]["target"]["kind"]=="PRIOR_TASK":public_legacy_result(d["result"])
        else:public_audio_result(d["result"])
    elif s=="CLOSED":
        fields(d,("closure","exposure_count"));closure(d["closure"]);integer(d["exposure_count"])
    else:require(d is None,"unexpected response data")
    return copy.deepcopy(x)
def envelope(request_id,status,reason,data=None):
    return response(dict(request_id=request_id,status=status,reason=reason,scope=SCOPE,learner_effect="NOT_TESTED",independent_credit=False,data=data))
