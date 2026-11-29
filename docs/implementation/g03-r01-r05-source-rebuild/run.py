"""Actual fixed-version source data checks and non-admissible inference guard.
No new canonical qualification or oracle claimed."""
import json,hashlib,collections,sys,unicodedata,subprocess
from pathlib import Path
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
SRC=Path(sys.argv[1])
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
sources=[
 ('U16-DATA','Unihan.zip','https://www.unicode.org/Public/16.0.0/ucd/Unihan.zip','b8f000df69de7828d21326a2ffea462b04bc7560022989f7cc704f10521ef3e0'),
 ('U16-TR38','tr38-37.html','https://www.unicode.org/reports/tr38/tr38-37.html','4549605a5e6b40bb19c8632c298defdff1ff373f538a777436f7a3145e688413'),
 ('U16-CH18','chapter18.html','https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-18/','3ec1255cbe4f6096937732cbd6caca31e82a4c5b405d39bbd5b187f7216477b4')]
for i,p,u,h in sources:assert sha(SRC/p)==h
z=ZipFile(SRC/'Unihan.zip');chars='脏臟髒买卖買賣行水河海林森';wanted={f'U+{ord(c):04X}' for c in chars}
props={'kMandarin','kHanyuPinyin','kRSUnicode','kTotalStrokes','kTraditionalVariant','kSimplifiedVariant','kIRG_GSource','kIRG_TSource'}
data={};loc=[]
for name in ('Unihan_Variants.txt','Unihan_Readings.txt','Unihan_IRGSources.txt'):
 raw=z.read(name);assert b'16.0.0' in raw[:2000]
 for n,l in enumerate(raw.decode().splitlines(),1):
  v=l.split('\t')
  if len(v)==3 and v[0] in wanted and v[1] in props:
   c=chr(int(v[0][2:],16));assert (c,v[1]) not in data
   data[c,v[1]]=v[2];loc.append(dict(codepoint=v[0],property=v[1],value=v[2],member=name,line=n,member_sha256=hashlib.sha256(raw).hexdigest()))
def get(c,p):return data.get((c,p))
def ids(s):
 # Finite supported operands only; do not claim generic Unicode IDS parser.
 if type(s)is not str or len(s)>20:return 'HOLD'
 def parse(i):
  if i>=len(s):raise ValueError()
  c=s[i]
  if c in '⿰⿱':
   a,j=parse(i+1);b,k=parse(j);return [c,a,b],k
  if c not in '木水口日月':raise ValueError()
  return c,i+1
 try:
  a,n=parse(0);return a if n==len(s) else 'HOLD'
 except ValueError:return 'HOLD'
def positions(t,path=()):
 if type(t)is str:return [list(path)] if t=='木' else []
 return positions(t[1],path+(0,))+positions(t[2],path+(1,))
def detone(x):return ''.join(c for c in unicodedata.normalize('NFD',x) if c not in '\u0300\u0301\u0304\u030c')
cases=[]
def check(id,actual,expected):
 assert actual==expected,(id,actual,expected);cases.append(dict(id=id,actual=actual,author_expected=expected,passed=True))
check('H02.variant.forward',get('脏','kTraditionalVariant').split(),['U+81DF','U+9AD2'])
check('H02.variant.reverse',[get(c,'kSimplifiedVariant') for c in '臟髒'],['U+810F']*2)
check('H02.variant.ambiguous',len(get('脏','kTraditionalVariant').split())>1,True)
check('H02.identity',[get('林','kIRG_GSource'),get('林','kIRG_TSource')],['G0-4156','T1-4E2F'])
check('H02.radical',[get(c,'kRSUnicode') for c in '水河海'],['85.0','85.5','85.7'])
check('H02.radical.reading',[get(c,'kMandarin') for c in '河海'],['hé','hǎi'])
check('H02.IDS.binary',ids('⿰木木'),['⿰','木','木'])
check('H02.IDS.nested',ids('⿱木⿰木木'),['⿱','木',['⿰','木','木']])
for s in ('','⿰木','⿰木木木','⿱木A','⿰木⿱木','木木','⿲木木木'):
 check('H02.IDS.reject.'+repr(s),ids(s),'HOLD')
check('H02.IDS.distinct',ids('⿰木木')!=ids('⿱木木'),True)
check('H02.positions.flat',positions(ids('⿰木木')),[[0],[1]])
check('H02.positions.nested',positions(ids('⿱木⿰木木')),[[0],[1,0],[1,1]])
check('H02.polyphone.default',get('行','kMandarin'),'xíng')
check('H02.polyphone.extra','háng' in get('行','kHanyuPinyin').split(':')[1].split(','),True)
check('H01.tones',[get(c,'kMandarin') for c in '买買卖賣'],['mǎi','mǎi','mài','mài'])
check('H03.tones.segment',detone(get('买','kMandarin'))==detone(get('卖','kMandarin')),True)
check('H03.tones.full',get('买','kMandarin')==get('卖','kMandarin'),False)
# R05: precise scope decision based on #53 exact reviewed current packet.
p=D/'g03-scope-adjudication/adjudication-input.json'
assert sha(p)=='5e4652650fa98ee7d56f5376c04e5c3e9238bb3df77c6beb2b00865f541c10ba'
a=load(p);claims=a['claim_rows'];blocked='K01.01.04.D4.06'
rows={canon(r['ref']):r for r in claims}
def state(ref):
 r=rows.get(canon(ref))
 if not r:return 'HOLD_UNKNOWN_IDENTITY'
 if r['ref']['stable_id']==blocked:return 'HOLD_DEPENDENT_INFERENCE'
 if r['canonical_status']!='CANDIDATE' or r['proposed_review_route']=='EXCLUDE_NONCANDIDATE_OR_PRIOR_EXCLUSION':return 'EXCLUDED'
 return 'PRIOR_SCOPE_REVIEW_ONLY'
def classify(q):
 k=q['path'][0];kind=q['ref']['kind']
 if k=='refinement_of' and kind=='Claim':return 'LINEAGE_NOT_PREMISE'
 if k=='supersedes_refs' and kind=='Claim':return 'LINEAGE_NOT_PREMISE'
 if k=='locator_refs' and kind=='Locator' and q['status']=='HOLD':return 'UNVERIFIED_LOCATOR_NOT_EVIDENCE'
 return 'NOT_CLASSIFIED'
edges=[]
for r in claims:
 if r['canonical_status']!='CANDIDATE':continue
 for q in r['typed_dependencies']:
  if q['ref']['kind']=='Claim' and q['path'][0] in ('refinement_of','supersedes_refs') or q['ref']['kind']=='Locator' and q['status']=='HOLD':
   k=classify(q);assert k!='NOT_CLASSIFIED'
   edges.append(dict(source=r['ref'],source_sha256=r['canonical_sha256'],target=q,disposition=k,active_inference_allowed=False))
counts=collections.Counter((e['target']['path'][0],e['target']['status']) for e in edges)
check('R05.refinement.HOLD',counts['refinement_of','HOLD'],24)
check('R05.refinement.CANDIDATE',counts['refinement_of','CANDIDATE'],23)
check('R05.supersedes.HISTORICAL',counts['supersedes_refs','HISTORICAL'],3)
check('R05.locator.HOLD',counts['locator_refs','HOLD'],56)
b=next(r for r in claims if r['ref']['stable_id']==blocked)
check('R05.excluded_dependent',state(b['ref']),'HOLD_DEPENDENT_INFERENCE')
old=next(r for r in claims if r['ref']['stable_id']=='K01.01.04.D4.04')
check('R05.excluded_parent',state(old['ref']),'EXCLUDED')
check('R05.wrong_version',state(dict(b['ref'],version='UNKNOWN')),'HOLD_UNKNOWN_IDENTITY')
direct=[]
for owner in a['composition_owners']:
 for c in owner['composition_records']:
  for q in c['dependencies']:
   if q['ref']['kind']=='Claim':
    direct.append(dict(composition=c['ref'],target=q['ref'],target_sha256=q['canonical_sha256'],admission=state(q['ref'])))
check('R05.composition_occurrences',len(direct),145)
check('R05.no_direct_blocked_premise',all(x['admission']=='PRIOR_SCOPE_REVIEW_ONLY' for x in direct),True)
# No generic graph runtime is claimed. The proposed guard is scoped to exact
# current identities; every inference over lineage/held locator fails closed.
check('R05.lineage_not_inference',all(e['active_inference_allowed'] is False for e in edges),True)
C=load(HERE/'claims.json');assert len(C)==9
rq={t['requirement_id']:t for t in a['topic_rows']}
for c in C:
 assert c['rq'] in rq and rq[c['rq']]['disposition']=='HOLD_REQUIRED_PROFESSIONAL_DEPTH'
 assert c['id'].startswith(rq[c['rq']]['owner']+'.') and c['remaining'] and len(c['views'])==4
 c['requirement_pin']=rq[c['rq']]['requirement_sha256']
out=dict(status='AUTHOR_SOURCE_AND_SCOPE_DELTA_CHECKED_PENDING_INDEPENDENT_REVIEW',sources=[dict(id=i,url=u,sha256=h,version='Unicode 16.0',access='ACTUAL_BYTES',rights='PUBLIC_SOURCE_READ_ONLY_NO_REPUBLICATION_GRANT') for i,p,u,h in sources],source_data=loc,claims=C,cases=cases,scope_guard=dict(packet_sha256=sha(p),dependent_claim=b['ref'],disposition='HOLD_DEPENDENT_INFERENCE',edges=edges,direct_composition_claim_occurrences=direct,scope='PROPOSED_EXACT_IDENTITY_USE_GUARD_NOT_REGISTERED_RUNTIME'),full_RQ_pass=0,approved=False,remaining='All nine RQs remain partially covered only; no canonical replacement or changed consumer tuple.')
(HERE/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('NEW CLAIMS',len(C),'ACTUAL SOURCE ROWS',len(loc),'CHECKS',len(cases),'ROLE EDGES',len(edges),'DIRECT CLAIM OCCURRENCES',len(direct))
