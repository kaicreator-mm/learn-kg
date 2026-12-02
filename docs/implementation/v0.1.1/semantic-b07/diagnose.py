"""Actual B07 diagnostic algorithm, first run against B06 coverage.
Preserve source rows and prior candidates; no qualification. Coarse signatures do not
yet split slash-separated alternate readings (e.g. 谁); diagnostic follow-up required.
"""
import argparse, pathlib, hashlib, json, re, unicodedata as ud, collections
P=pathlib.Path
ROOT=P(__file__).resolve().parents[4]
D=P(__file__).resolve().parent
PINS=[
('BASE','knowledge/v0.1.0/chinese-core-semantics-v03/H03.jsonl','ab40e070b0d7e676751399a4b682e2ba205da0a7b654bcb56c76777d027d9cee','0.1.0-hsk-core-semantics-candidate-3'),
('B01','knowledge/v0.1.1/chinese-basic-b01/H03.jsonl','8d74eb7bfb4df0f791710e6bb387fa3137d3df9b59440f266e149d917505d76f','0.1.1-hsk-basic-b01'),
('B03','knowledge/v0.1.1/chinese-basic-b03/H03.jsonl','02f97f278e9b5a8a3ab3823def2292bd9165700645af1b3e612a83f641ea531f','0.1.1-hsk-basic-b03'),
('B04','knowledge/v0.1.1/chinese-basic-b04/H03.jsonl','511f6020da99f2cf9ef5c18a9d585fda06ebe5a70519e11c8f33f65fda9ca1e3','0.1.1-hsk-basic-b04'),
('B05','knowledge/v0.1.1/chinese-basic-b05/H03.jsonl','47945cc90439cb6a1ae02478f108fa0a838e3eba896be95991de7c368e27c3ad','0.1.1-hsk-basic-b05'),
('B06','knowledge/v0.1.1/chinese-basic-b06/H03.jsonl','1d095cb8e49731577109eedcacf760845f97adaa840c52f5d6b655275fdabe4e','0.1.1-hsk-basic-b06')]
POS={'名词':'名','时间名词':'名','方位词':'名','方位名词':'名','时间词':'名','动词':'动','动词短语':'动','动词性表达':'动','能愿动词':'动','形容词':'形','形容词性表达':'形','副词':'副','副词性表达':'副','量词':'量','数词':'数','数词性表达':'数','数量表达':'数量','代词':'代','指示代词':'代','疑问代词':'代','代词性短语':'代','连词':'连','介词':'介','助词':'助','后缀':'后缀','前缀':'前缀','叹词':'叹','专名':'名','名词性表达':'名'}
TOKENS={'名','动','形','副','代','量','数','助','连','介','叹','前缀','后缀','数量','拟声','区别'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
def signature(s):
 letters=[];tones=[];marks={'\u0304':1,'\u0301':2,'\u030c':3,'\u0300':4}
 for c in ud.normalize('NFD',s.lower().replace('v','ü')):
  if c in marks:tones.append(marks[c])
  elif c=='\u0308' and letters and letters[-1]=='u':letters[-1]='v'
  elif c in 'abcdefghijklmnopqrstuvwxyz':letters.append(c)
  elif c in '1234':tones.append(int(c))
 return ''.join(letters),tones
def source_parts(raw):
 parts=re.split(r'\s+(?=[\u4e00-\u9fff（(])',raw.strip(),maxsplit=1)
 r=parts[0];p=parts[1] if len(parts)>1 else ''
 mandatory=re.sub(r'（[^）]*）|\([^)]*\)','',p)
 allpos={v.strip() for v in re.split(r'[、，,（）()\s]+',p) if v.strip()}
 required={v.strip() for v in re.split(r'[、，,\s]+',mandatory) if v.strip()}
 return r,p,required&TOKENS,(allpos-required)&TOKENS,allpos-TOKENS
def reading_status(source,authored):
 a,at=signature(source);b,bt=signature(authored)
 if a!=b:return 'SPELLING_DIFFERENCE'
 if at==bt:return 'COARSE_MATCH'
 au=authored.split()
 if au and len(at)==len(bt) and len(at)>=2 and at[1:]==bt[1:] and ((au[0]=='yi1' and at[0]==(2 if bt[1]==4 else 4)) or (au[0]=='bu4' and at[0]==2 and bt[1]==4)):
  return 'INITIAL_YI_BU_SANDHI_CANDIDATE'
 return 'TONE_DIFFERENCE'
def load():
 catalog={}
 for batch,path,pin,version in PINS:
  f=ROOT/path;assert sha(f)==pin
  rs=list(map(json.loads,f.open()));by={r['stable_id']:r for r in rs}
  ss=collections.defaultdict(list)
  for r in rs:
   if r['kind']=='Sense':ss[r['lexeme_ref']['stable_id']].append(r)
  for r in rs:
   if r['kind']=='Lexeme':
    catalog[(version,r['stable_id'])]=dict(batch=batch,lexeme=r,readings=[by[q['stable_id']]['notation'] for q in r['reading_refs']],senses=ss[r['stable_id']])
 return catalog
def run(source,local):
 assert sha(source)=='3e7856392f38b6e49388784d6de2ecfa63e72979315234a73fc0b5af0adc1560'
 src=json.loads(source.read_text());assert [r['ordinal'] for r in src]==list(range(1,1001))
 catalog=load();rows=[];tot=collections.Counter();by_level=collections.defaultdict(collections.Counter)
 for s in src:
  reading,p,req,opt,unknown=source_parts(s['reading_pos_raw']);candidates=[];covered=set();optional_covered=set()
  for group in s['matched']:
   for ref in group['refs']:
    z=catalog[(ref['version'],ref['stable_id'])];assert z['lexeme']['lemma']==s['form_candidate']
    assert sorted(ref['sense_ids'])==sorted(q['stable_id'] for q in z['senses'])
    rd=[dict(reading=t,status=reading_status(reading,t)) for t in z['readings']]
    good=any(q['status'] in ('COARSE_MATCH','INITIAL_YI_BU_SANDHI_CANDIDATE') for q in rd)
    senses=[dict(id=q['stable_id'],pos=q['part_of_speech'],pos_hint=POS.get(q['part_of_speech']),gloss=q['gloss']) for q in z['senses']]
    matched={q['pos_hint'] for q in senses if q['pos_hint']} if good else set()
    covered|=req&matched;optional_covered|=opt&matched
    candidates.append(dict(batch=z['batch'],version=ref['version'],lexeme_id=ref['stable_id'],readings=rd,senses=senses))
  rs={q['status'] for c in candidates for q in c['readings']};good=bool(rs&{'COARSE_MATCH','INITIAL_YI_BU_SANDHI_CANDIDATE'})
  status='COARSE_MATCH' if 'COARSE_MATCH' in rs else 'INITIAL_YI_BU_SANDHI_CANDIDATE' if good else 'TONE_DIFFERENCE' if 'TONE_DIFFERENCE' in rs else 'SPELLING_DIFFERENCE'
  gap=sorted(req-covered)
  x=dict(ordinal=s['ordinal'],level=s['base_level'],form=s['form_candidate'],raw_form=s['form_raw'],source_reading=reading,source_pos=p,required_pos=sorted(req),optional_pos=sorted(opt),unknown_source_pos=sorted(unknown),reading_status=status,covered_required_pos=sorted(covered),missing_required_pos=gap,missing_optional_pos=sorted(opt-optional_covered),candidates=candidates,qualification='DIAGNOSTIC_ONLY_NOT_SEMANTIC_ACCEPTANCE')
  rows.append(x)
  for c in (tot,by_level[str(s['base_level'])]):
   c['rows']+=1;c['reading_'+status]+=1
   c['required_pos_slots']+=len(req);c['covered_required_pos_slots']+=len(covered);c['missing_required_pos_slots']+=len(gap)
   c['rows_required_pos_gap']+=bool(gap);c['rows_no_explicit_known_pos']+=not req;c['rows_unknown_source_pos']+=bool(unknown)
   c['optional_pos_slots']+=len(opt);c['missing_optional_pos_slots']+=len(opt-optional_covered);c['numbered_rows']+=s['form_raw']!=s['form_candidate']
 local.mkdir(parents=True,exist_ok=True);dump(local/'lexical-diagnostics.json',rows)
 summary=dict(status='ACTUAL_COARSE_DIAGNOSTIC_ONLY',overall=dict(tot),by_level={k:dict(v) for k,v in sorted(by_level.items())},source_coverage_sha256=sha(source),local_diagnostics_sha256=sha(local/'lexical-diagnostics.json'),pins=PINS,qualification='NO_SEMANTIC_OR_OFFICIAL_PROMOTION')
 dump(D/'diagnostic-summary.json',summary);print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=P,required=True);p.add_argument('--local',type=P,required=True);a=p.parse_args();run(a.source,a.local)
