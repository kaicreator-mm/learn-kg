"""MM02 bounded, source-first teaching knowledge. No archive extraction or learner execution."""
import argparse,collections,hashlib,json,pathlib,zipfile
P=pathlib.Path
HERE=P(__file__).resolve().parent
IMPL=HERE.parents[2]
SKILL=IMPL/"v0.1.2/teaching-knowledge-r1/content/skills/skills-records.jsonl"
L2=IMPL/"v0.1.1/full-source/r5-l2-copybook-full-receipt.json"
L3=IMPL/"v0.1.1/full-source/r4-l3-characters-01-index.json"
MEMBER="canonical/knowledge/v0.1.1/chinese-integrated-r5-batch032-candidate/"
VERSION="0.1.1-hsk-integrated-r5-batch032-candidate"
ARCHIVE_HASH="2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d"
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def identity(x,package="chinese",version=VERSION):
    return {k:x.get(k,{"package_id":package,"version":version}.get(k)) for k in ("package_id","version","owner","kind","stable_id")}
def index(raw):
    rows=[json.loads(x) for x in raw.splitlines() if x.strip()]
    d={x["stable_id"]:x for x in rows};assert len(d)==len(rows)
    return d
def build(archive):
    assert sha(archive.read_bytes())==ARCHIVE_HASH
    sources={}
    def add(key,raw,kind,path):
        sources[key]={"kind":kind,"path":path,"sha256":sha(raw)}
        return raw
    skill=index(add("skills",SKILL.read_bytes(),"INHERITED_GIT_FILE",str(SKILL.relative_to(IMPL.parent.parent))))
    assert len(skill)==129 and sources["skills"]["sha256"]=="dd0a86bb777c97a0784df77860b3a47e89f8d7ec040a107563184f35ff55da29"
    l2=json.loads(add("copybook_l2",L2.read_bytes(),"INHERITED_GIT_FILE",str(L2.relative_to(IMPL.parent.parent))))
    l3=json.loads(add("copybook_l3",L3.read_bytes(),"INHERITED_GIT_FILE",str(L3.relative_to(IMPL.parent.parent))))
    with zipfile.ZipFile(archive) as z:
        h2=index(add("H02",z.read(MEMBER+"H02.jsonl"),"EXACT_ARCHIVE_MEMBER",MEMBER+"H02.jsonl"))
        h3=index(add("H03",z.read(MEMBER+"H03.jsonl"),"EXACT_ARCHIVE_MEMBER",MEMBER+"H03.jsonl"))
        h4=index(add("H04",z.read(MEMBER+"H04.jsonl"),"EXACT_ARCHIVE_MEMBER",MEMBER+"H04.jsonl"))
    def source(k,row):
        return {"source":k,"source_sha256":sources[k]["sha256"],"record_sha256":sha(dump(row).encode()),"ref":identity(row)}
    def goal(n):
        k=f"H04.B13.MEMBERSHIP.TASK.L{n}.01" if n<=3 else f"H04.B17B.T{n}.01.MEMBER"
        return h4[k]
    def base(id,group,construct,level,g,refs,conditions,positive,refusal,feedback,limits,availability):
        return dict(id=id,group=group,construct=construct,level=level,goal=identity(g),sources=[source("H04",g),*refs],origin="PROJECT_AUTHORED_TEACHING_DESIGN",conditions=conditions,positive_example=positive,refusal_example=refusal,feedback=feedback,limitations=limits,availability=availability,learner_effect="NOT_TESTED",qualification="DESIGN_ONLY",official="NONE")
    rules={
      "listening":("LISTENING",["先用支架音频练习辨认信息，再用不同、经准入的音频检验理解；不给文本或答案。","按提问槽位评分，未听清为UNKNOWN；姓名听辨用已声明的拼音格式，不要求唯一汉字。"],"指出漏听或混淆的信息，允许澄清；撤去支架，换不同音频；不把文本代理当听力。"),
      "speaking":("SPEAKING",["先示范，撤去范句后在真实口头信息差任务中回应；实际语音与同意、上下文分别记录。","记录相关性、信息正确与确认/澄清，流利度和发音另记；不把示范TTS当学习者。"],"针对缺失信息和交际确认给反馈；实际语音评分未经核定则HOLD，不生成口音或等级分。"),
      "reading":("READING",["先示范定位依据，独立材料换新并撤掉答案提示；以文本理解而非朗读速度为构念。"],"回指原文本依据，区分原文、推断与未知；必要时给定位提示，再换新文本。"),
      "writing":("CONTROLLED_WRITING",["先看示范，独立受控键盘任务用不同资料，无完整范句。","分别观察所要求的信息、语义和表达；不据键盘推断笔迹或笔顺。"],"指出缺失或无依据的信息，给局部修改提示，撤去示范后另用新资料；未核定开放写作评分HOLD。")
    }
    out=[]
    for n in range(1,7):
        for category,(construct,conditions,feedback) in rules.items():
            pref=f"TK.TK04.L{n}.{category}"
            if pref+".P" not in skill:
                assert (n,category)==(1,"writing") and skill[pref+".C"]["status"]=="HOLD"
                continue
            p,neg,m=(skill[pref+"."+x] for x in ("P","N","M"))
            g=goal(n);gid=identity(g)
            assert p["goal_refs"]==neg["goal_refs"]==m["goal_refs"]==[gid]
            assert p["method_ref"]==identity(m) and neg["method_ref"]==identity(m)
            assert m["positive_case_refs"]==[identity(p)] and m["negative_case_refs"]==[identity(neg)]
            assert all(x["stable_id"] in skill and identity(skill[x["stable_id"]])==x for x in p["evidence_refs"])
            r=base(f"MM02.{category.upper()}.L{n}",category,construct,n,g,[source("skills",x) for x in (m,p,neg)],conditions,{"support":p["support_task"],"independent":p["independent_task"],"expected_observation":p["expected_observation"]},{"condition":p["contraindication"],"disposition":"HOLD_INDEPENDENT_CREDIT","recovery":neg["independent_task"]},feedback,p["limitations"]+["原方法/案例为限定候选；本记录不授予TaskSpec、媒体验收或学习者资格。"],p["material_availability"])
            r["method_ref"]=identity(m);r["positive_case_ref"]=identity(p);r["negative_case_ref"]=identity(neg);r["evidence_refs"]=p["evidence_refs"];r["source_modality"]=p["modality"]
            if category=="listening":r["availability"]="PRIOR_RESTRICTED_L3" if n==3 else "HOLD_AUDIO"
            if category=="speaking":r["availability"]="ROLE_CARD_ONLY_LIVE_RESPONSE_HOLD"
            out.append(r)
    # Reading notation is evidence for a proposed exercise, not a phone inventory,
    # a new HSK membership or measured surface pronunciation. Existing target
    # is a contextual teaching anchor; preserve exact lexical reading identities.
    phon=[
      ("INITIAL",1,"PHONETIC_CONTRAST",[("H03.CORE.L001.READ","shi4"),("H03.B03.L0198.READ","si4")],"是/四：同为四声的拼音声母对照练习，不声称只改变一个声学变量；先听经核定材料后选择所听拼音，再换不同音频。","只看字形或读拼音、未听真实刺激","若混淆，分别示范舌位与发音，重新听不同实例；不从文字答对推断发音。"),
      ("FINAL",1,"PHONETIC_CONTRAST",[("H03.B01.L4973fbb95f2d4978.READ","ban1"),("H03.B01.L41aa5bb9e4d3373b.READ","bang1")],"班/帮：相同声母和一声的前后鼻韵尾对照，选择听到的词或拼音。","没有合格音频或先看答案","反馈韵尾区别，变换词例，不将词义猜中等同辨音。"),
      ("TONE",5,"PHONETIC_CONTRAST",[("H03.CORE.L011.READ","mai3"),("H03.CORE.L012.READ","mai4")],"买/卖：相同音节的三声与四声对照，先隔离音节再进入原创交易语境。","只凭情景猜测或音频内容未经核定","将词义、声调辨识和实际发音分别观察；换新音频复查。"),
      ("NEUTRAL",2,"PHONETIC_CONTRAST",[("H03.CORE.L017.READ","xi3 huan5")],"喜欢：源记录第二音节记为5；在真实音频中观察轻声音节与词组的整体听辨。","从数字5直接推断实际时长或音高","先核定实例，描述听到的变化，不把拼音记法当声学测量。"),
      ("CONTEXT_TONE",1,"PRONUNCIATION",[("H03.B03.L0147.READ","ni3 hao3"),("H03.B01.Le4ab4c6b6aeb2046.READ","bu4"),("H03.B03.L0254.READ","yi1")],"你好、不、一：保留词汇本调；在问候、否定和数量原创语境分别比较语流，候选设计待实际语音和专业核定。","将词汇本调直接等同实际语流，或用TTS作为学习者发音","记录实际语流与词汇记法分开；无核定评分器或真实录音则HOLD。")
    ]
    for name,n,construct,readings,pos,neg,fb in phon:
        refs=[];notation=[]
        for k,v in readings:
            x=h3[k];assert x["kind"]=="Reading" and x["notation"]==v
            refs.append(source("H03",x));notation.append({"ref":identity(x),"notation":v,"source_scope":x["reading_scope"]})
        g=goal(n);m=skill[f"TK.TK04.L{n}.{'speaking' if construct=='PRONUNCIATION' else 'listening'}.M"]
        refs.append(source("skills",m))
        r=base("MM02.PHONETICS."+name,"phonetics",construct,n,g,refs,["原读音记法只作词汇证据；示例为项目原创教学设计，目标任务仅作适用语境，不宣称专项等级成员。","真实、经准入的音频方可作听辨；发音需实际语音和适用评价器。"],{"design":pos,"expected_observation":"分别记录指定对照或实际语流、未知及支持状态；非已测能力。"},{"condition":neg,"disposition":"HOLD"},fb,["现有冻结包未建立完整声母/韵母/声调/变调专业规则来源；不推断声学参数或全范围音系资格。","轻声及变调仅为待验证教学设计，原词汇本调不改。"],"HOLD_AUDIO_OR_PHONETIC_WITNESS")
        r["method_ref"]=identity(m);r["lexical_readings"]=notation
        out.append(r)
    # Actual source membership distinguishes reading from writing; copybook row
    # demonstrates glyph and label only, not a verified stroke sequence.
    row2=l2["records"][0];assert row2["glyph"]=="啊" and row2["character_id"]=="H02.B08.U554A"
    row3=next(r for r in l3["rows"] if r[2]=="安" and r[4]=="PRACTICE_START");assert row3[5]=="H02.B08.U5B89"
    for suffix,n,construct,goal_id,char,row,src,positive,negative,fb in [
        ("L2_FORM",2,"CHARACTER_FORM","H04.B21G.READ.L2.R0001","啊",row2,"copybook_l2","先识别字帖行首字形啊，再从新字形选项辨认相同字；部件/意义仅在有独立来源时另教。","据字帖标签推断完整音义、部件或书写资格","反馈字形辨认；缺来源的部件与语义标UNKNOWN。"),
        ("L3_FORM",3,"CHARACTER_FORM","H04.B21G.READ.L3.R0003","安",row3,"copybook_l3","辨认字帖中的安，再以不同排版辨认同字；用实际来源语境区分字形与意义。","把同码点当同读音、同语义或已掌握","指出字形位置或混淆；音义另绑定词汇证据。"),
        ("L3_STROKE",3,"STROKE_ORDER","H04.B21G.WRITE.L3.R0001","安",row3,"copybook_l3","在原始字形身份基础上练习；仅在有来源核定的笔画序列和实际时序轨迹时比较顺序。当前允许明确标记的合成轨迹运输测试。","从静态图、描红结果或键盘输入推断笔顺","先核定笔顺来源；无真实时序证据仅反馈可观察字形，顺序HOLD。")
    ]:
        g=h4[goal_id];cid=row["character_id"] if isinstance(row,dict) else row[5];c=h2[cid]
        assert c["character"]==char and identity(c) in g["semantic_refs"]
        r=base("MM02.CHARACTER."+suffix,"character",construct,n,g,[source("H02",c)],["实际大纲成员模式与字形身份分别核对。","字帖行首和拼音标签不是完整笔画轨迹。"],{"design":positive,"expected_observation":"字形身份或合法时序证据分别记录。"},{"condition":negative,"disposition":"HOLD"},fb,["字帖来源索引已核定行头身份，不代表笔画顺序、部件、单字义项或声学资格。","当前真实手写评价未核定。"],"HOLD_STROKE_SOURCE" if construct=="STROKE_ORDER" else "SOURCE_GLYPH_ONLY")
        r["method_ref"]={"kind":"AuthoredMethod","stable_id":r["id"]+".METHOD","owner":"MM02","package_id":"multimodal","version":"0.1.6-multimodal-r1"}
        r["authored_method"]={"ref":r["method_ref"],"origin":"PROJECT_AUTHORED_TEACHING_DESIGN","conditions":r["conditions"],"procedure":positive,"observable":"字形识别或有源时序轨迹分别记录","refusal":negative,"feedback":fb,"qualification":"DESIGN_ONLY"}
        r["copybook_row"]={"source":src,"source_sha256":sources[src]["sha256"],"record_sha256":sha(dump(row).encode()),"row":row}
        out.append(r)
    g=goal(6);m=skill["TK.TK04.L6.writing.M"];p=skill["TK.TK04.L6.writing.P"];neg=skill["TK.TK04.L6.writing.N"]
    r=base("MM02.WRITING.OPEN_L6","writing","OPEN_WRITING",6,g,[source("skills",x) for x in (m,p,neg)],["在受控文本设计基础上提出原创开放写作练习，保留条件、事实/意见和结果边界；非原任务升级。"],{"design":"就虚构事务撰写说明，说明条件、意见、下一步和未定结果；只提供描述性反馈。","expected_observation":"语义完整与条件/结果区分；不自动评分。"},{"condition":"没有适用开放评分器，或文本由AI/范文生成","disposition":"HOLD"},"提示事实/意见混淆或未明确的条件，不给官方分数或等级达成。",["原受控键盘候选不证明开放写作；实际评分器和学习者效果未核定。"],"HOLD_OPEN_SCORER")
    r["method_ref"]=identity(m);out.append(r)
    ids=[x["id"] for x in out];assert len(ids)==len(set(ids))
    assert set(x["group"] for x in out)=={"phonetics","listening","speaking","character","reading","writing"}
    assert set(x["level"] for x in out)==set(range(1,7))
    assert all(x["sources"] and x["conditions"] and x["positive_example"] and x["refusal_example"] and x["feedback"] and x["limitations"] for x in out)
    gaps=[
      {"id":"GAP.L1.WRITING","source":source("skills",skill["TK.TK04.L1.writing.C"]),"status":"HOLD","reason":"原一级写作覆盖行HOLD；无正例/独立任务，禁止自动补成已覆盖。"},
      {"id":"GAP.PHONETIC.ACOUSTIC","status":"HOLD","reason":"词汇拼音候选不是完整音系规则、语流或专业声学见证；Gemini只按实际目标生成原创例，内容与来源另核。"},
      {"id":"GAP.CHARACTER.SOURCE","status":"HOLD","reason":"二三级字帖实际行头绑定有限；其他级别书写、部件、笔顺及真实轨迹无完整证据，不能从字形或键盘推断。"},
      {"id":"GAP.MEDIA","status":"HOLD","reason":"19条音频仍未正式准入；L3旧限制不变；真实听力支架/独立和示范需要MM03/MM04实际证据。"},
      {"id":"GAP.SPEECH_OPEN_WRITING","status":"HOLD","reason":"真实发音、互动、笔迹和开放写作未核定评分器；合成、文本、ASR代理不等于真实表现。"},
      {"id":"GAP.HSK7_9","status":"NOT_STARTED","reason":"本有限任务只绑定已有HSK1–6目标；7–9不宣称覆盖。"}]
    return {"schema":"learn-kg-v016-mm02-knowledge-1","archive_sha256":ARCHIVE_HASH,"sources":sources,"count":len(out),"groups":dict(collections.Counter(x["group"] for x in out)),"records":out,"gaps":gaps,"qualification":"SCOPED_DESIGN_ONLY","learner_effect":"NOT_TESTED","media_admitted":0}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("archive",type=P);ap.add_argument("output",type=P);a=ap.parse_args()
    result=build(a.archive)
    a.output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MM02_SOURCE_BOUND",json.dumps({k:v for k,v in result.items() if k in ("count","groups","qualification","media_admitted")},ensure_ascii=False))
