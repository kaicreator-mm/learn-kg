"""Pure bounded slot scoring. No media admission, speech recognition or learner credit."""
import hashlib,json,re,unicodedata
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
TONE={"\u0304":1,"\u0301":2,"\u030c":3,"\u0300":4}
def syllable(raw):
    s=unicodedata.normalize("NFD",raw.casefold().strip())
    s=s.replace("u:","u\u0308").replace("v","u\u0308")
    n=None
    if s and s[-1] in "12345":n=int(s[-1]);s=s[:-1]
    marks=[TONE[c] for c in s if c in TONE]
    if len(marks)>1 or (n is not None and marks and n!=marks[0]):raise ValueError("ambiguous tone")
    s=unicodedata.normalize("NFC","".join(c for c in s if c not in TONE))
    if not re.fullmatch("[a-zü]+",s):raise ValueError("pinyin syllable")
    return s,n if n is not None else marks[0] if marks else None
def pinyin_matches(response,expected):
    """Accept spaced syllables, marked/numbered/unmarked. Explicit wrong tone rejects."""
    a=[syllable(x) for x in re.split(r"[\s'-]+",response.strip()) if x]
    b=[syllable(x) for x in expected]
    return len(a)==len(b) and all(x[0]==y[0] and (x[1] is None or x[1]==y[1]) for x,y in zip(a,b))
def score(original,original_hash,rules,response):
    """Original exact question/answer bound by caller's trusted source manifest.
    rules: asked slots only; contextual extras preserved in original, never scored.
    Each rule is an exact value, explicit aliases, unordered distinct materials,
    or pinyin syllables. Missing/invalid response is UNKNOWN, wrong asked content
    INCORRECT. No implied learner qualification.
    """
    if digest(original)!=original_hash or set(original)!={"question","expected_answer"}:raise ValueError("original drift")
    answers=original["expected_answer"]
    if not isinstance(answers,dict) or not isinstance(rules,dict) or not rules or not set(rules)<=set(answers):raise ValueError("slot scope")
    if not isinstance(response,dict):return {"outcome":"UNKNOWN","slots":{}}
    out={}
    for k,r in rules.items():
        kind=r["kind"]
        allowed={"kind"} if kind in ("EXACT","UNORDERED") else {"kind","aliases"} if kind=="ALIASES" else {"kind","syllables"} if kind=="PINYIN" else set()
        if set(r)!=allowed:raise ValueError("rule kind")
        if kind=="PINYIN":
            if not isinstance(r["syllables"],list) or not r["syllables"] or not all(syllable(x)[1] is not None for x in r["syllables"]):raise ValueError("pinned pinyin tones")
        if kind=="ALIASES" and (not isinstance(r["aliases"],list) or not all(isinstance(x,str) and x for x in r["aliases"])):raise ValueError("aliases")
        if kind=="UNORDERED" and (not isinstance(answers[k],list) or len(set(answers[k]))!=len(answers[k])):raise ValueError("material source")
        v=response.get(k)
        if v is None or v=="" or v==[]:out[k]="UNKNOWN";continue
        if kind=="UNORDERED":
            if not isinstance(v,list) or not all(isinstance(x,str) for x in v):out[k]="UNKNOWN";continue
            ok=len(set(v))==len(v) and set(v)==set(answers[k])
        elif kind=="PINYIN":
            if not isinstance(v,str):out[k]="UNKNOWN";continue
            try:ok=pinyin_matches(v,r["syllables"])
            except ValueError:out[k]="UNKNOWN";continue
        elif kind=="ALIASES":
            if not isinstance(v,str):out[k]="UNKNOWN";continue
            ok=v.strip() in [answers[k],*r["aliases"]]
        else:
            if type(v) is not type(answers[k]):out[k]="UNKNOWN";continue
            ok=v==answers[k]
        out[k]="CORRECT" if ok else "INCORRECT"
    return {"outcome":"UNKNOWN" if "UNKNOWN" in out.values() else "INCORRECT" if "INCORRECT" in out.values() else "CORRECT","slots":out}
