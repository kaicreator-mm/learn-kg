"""Actual source-byte anchors and finite original Chinese task checks; no empirical claim."""
import json,hashlib,sys,copy
from pathlib import Path
from html.parser import HTMLParser
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
class Blocks(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.skip=0;self.buf=[];self.rows=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
  if t in ('p','li','h1','h2','h3','h4','div','br'):self.flush()
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
  if t in ('p','li','h1','h2','h3','h4','div'):self.flush()
 def handle_data(self,s):
  if not self.skip:self.buf.append(s)
 def flush(self):
  x=' '.join(''.join(self.buf).split());self.buf=[]
  if x:self.rows.append(x)
S=Path(sys.argv[1]);design=load(H/'design.json')
sources=[];data={}
for n,url,h in [
 ('overview','https://www.actfl.org/proficiency-guidelines-overview','16daf4687e29dff2ef17d921b47e5ead2726e25196581f0624fa7de8c862b408'),
 ('rpt','https://www.actfl.org/assessments/postsecondary-assessments/actfl-reading-proficiency-test-rpt','c6e63b86530fbee743246f3c5bccade74df490f744cdc7139de3eadf8bdda4fa'),
 ('wpt','https://www.actfl.org/assessments/postsecondary-assessments/writing-proficiency-test','d08fddd1cb03de5ee494038c6d4224327c9aac1838d4a20ad08b5f1be983be5a')]:
 f=S/(n+'.html');assert sha(f)==h;p=Blocks();p.feed(f.read_bytes().decode('utf-8',errors='replace'));p.flush();data[n]=p.rows
 anchors=sorted({a for d in design if d['source']==n for a in d['anchors']})
 sources.append(dict(id=n,url=url,sha256=h,bytes=f.stat().st_size,block_count=len(p.rows),anchors=[dict(index=i,normalized_text_sha256=hashlib.sha256(p.rows[i].encode()).hexdigest(),length=len(p.rows[i])) for i in anchors],rights='HOLD_CONSULTATION_NOT_PUBLICATION_GRANT'))
# Source predicates checked against precise text before producing hashes; no raw copyrighted blocks committed.
assert 'inferences and connections' in data['rpt'][199] and 'vocabulary and grammatical' in data['rpt'][204]
assert 'without access to revisions' in data['wpt'][161] and 'Length and organization' in data['wpt'][190]
assert 'four domains' in data['overview'][159] and 'Text type:' in data['overview'][163]
# Independent source/framework scope vs original finite method. Fixed original material; no measured learner.
passages={'A': ['周三图书馆上午九点开门。','因设备检修，二楼阅览室当天不开放。','读者可以到一楼借书。'],
          'B': ['公告：周四活动十点开始。','若下雨，活动改在室内。','公告未说明当天是否下雨。'],
          'C': ['小林建议增加晚间开放时间，因为白天上班。','小周指出晚间值班人手不足。','目前没有公布实际晚间需求调查。']}
def evaluate(x):
 kind=x['kind']
 if kind=='recognize':
  # Separate exact written token and given contextual paraphrase, not linguistic generalization.
  if x['passage']!='A' or x['line']!=2:return 'HOLD'
  return dict(recognition=int(x['token']=='检修'),meaning=int(x['meaning']=='检查并维修'),reading_level='UNKNOWN')
 if kind=='discourse':
  if x['passage']!='A' or x['evidence']!=[2,3]:return 'HOLD'
  return dict(main=int(x['main']=='二楼关闭但一楼可借书'),relation=int(x['relation']=='限制与替代'),whole_proficiency='UNKNOWN')
 if kind=='lookup':
  if x['source_sha256']!=dig(passages.get(x['passage'])):return 'HOLD'
  lines=passages.get(x['passage'])
  if not lines or type(x['line']) is not int or not 1<=x['line']<=len(lines):return 'HOLD'
  target={'A':(1,'九点'),'B':(1,'十点')}.get(x['passage'])
  if target is None:return 'HOLD'
  return dict(hit=int(x['line']==target[0] and x['value']==target[1] and x['value'] in lines[x['line']-1]),whole_comprehension='UNKNOWN')
 if kind=='inference':
  if x['passage']!='B' or x['evidence']!=[2,3]:return 'HOLD'
  if x['question']=='下雨时地点':return dict(value='室内',kind='CONDITIONAL_TEXT')
  if x['question']=='当天实际地点':return dict(value='UNKNOWN',kind='INSUFFICIENT_EVIDENCE')
  return 'HOLD'
 if kind=='argument':
  if x['passage']!='C' or x['claim_line']!=1 or x['counter_line']!=2 or x['unknown_line']!=3:return 'HOLD'
  return dict(claim=int(x['claim']=='增加晚间开放'),counter=int(x['counter']=='晚间人手不足'),external_truth='UNKNOWN',stance_scored=False)
 if kind=='confirm':
  if x['prompt']!='约定周三九点见，请确认。' or x['condition']!='INDEPENDENT_TEXT':return 'HOLD'
  return dict(goal=int(x['response'] in ('好的，周三九点见。','确认，周三九点见。')),writing_proficiency='UNKNOWN')
 if kind=='notice':
  # Closed original segment schema with exact accepted statements; order is task-specific.
  a=x['segments']
  if type(a)is not list or not all(type(v)is str for v in a):return 'HOLD'
  req=['通知','周四十点开始。','下雨改在室内。']
  return dict(required=sum(v in a for v in req),organization=int(a==req),length_is_criterion=False,writing_proficiency='UNKNOWN')
 if kind=='revision':
  if x['draft_actor']!='SYNTHETIC-ZH' or x['draft_pin']!=dig(x['draft']) or x['revision_pin']!=dig(x['revision']):return 'HOLD'
  if x['revision_actor']!='SYNTHETIC-ZH' or x['assistance'] is not False:return dict(category='ASSISTED_OR_EXTERNAL',independent=False,mastery='UNKNOWN')
  return dict(category='INDEPENDENT_FIXTURE_REVISION',independent=True,mastery='UNKNOWN')
 if kind=='modality':
  if x['requested']=='LISTENING' and x['delivered']!='AUDIO':return dict(status='DEFER_LISTENING',score=None)
  if x['requested']=='READING' and x['delivered']=='TEXT':return dict(status='ASSISTED_READING' if x['hint'] else 'INDEPENDENT_READING_FIXTURE',score=None)
  return 'HOLD'
 return 'HOLD'
checks=[]
def add(rq,view,x,y):
 z=evaluate(x);assert canon(z)==canon(y),(rq,view,z,y);checks.append(dict(rq=rq,view=view,input=x,input_sha256=dig(x),author_expected=y,actual=z,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
def variants(rq,b,items):
 for view,patch,y in items:add(rq,view,dict(b,**patch),y)
R='H06.'
variants(R+'03.01.RQ01',dict(kind='recognize',passage='A',line=2,token='检修',meaning='检查并维修'),[('FORWARD',{},dict(recognition=1,meaning=1,reading_level='UNKNOWN')),('REVERSE',dict(token='检修',meaning='购买'),dict(recognition=1,meaning=0,reading_level='UNKNOWN')),('INTERVENTION',dict(token='借书'),dict(recognition=0,meaning=1,reading_level='UNKNOWN')),('COUNTEREXAMPLE',dict(line=3),'HOLD')])
variants(R+'03.02.RQ01',dict(kind='discourse',passage='A',evidence=[2,3],main='二楼关闭但一楼可借书',relation='限制与替代'),[('FORWARD',{},dict(main=1,relation=1,whole_proficiency='UNKNOWN')),('REVERSE',dict(evidence=[1]),'HOLD'),('INTERVENTION',dict(relation='因果'),dict(main=1,relation=0,whole_proficiency='UNKNOWN')),('COUNTEREXAMPLE',dict(main='全馆关闭'),dict(main=0,relation=1,whole_proficiency='UNKNOWN'))])
variants(R+'03.03.RQ01',dict(kind='lookup',passage='A',source_sha256=dig(passages['A']),line=1,value='九点'),[('FORWARD',{},dict(hit=1,whole_comprehension='UNKNOWN')),('REVERSE',dict(line=2),dict(hit=0,whole_comprehension='UNKNOWN')),('INTERVENTION',dict(passage='B',source_sha256=dig(passages['B']),value='十点'),dict(hit=1,whole_comprehension='UNKNOWN')),('COUNTEREXAMPLE',dict(source_sha256='0'*64),'HOLD')])
variants(R+'03.04.RQ01',dict(kind='inference',passage='B',evidence=[2,3],question='下雨时地点'),[('FORWARD',{},dict(value='室内',kind='CONDITIONAL_TEXT')),('REVERSE',dict(evidence=[1]),'HOLD'),('INTERVENTION',dict(question='当天实际地点'),dict(value='UNKNOWN',kind='INSUFFICIENT_EVIDENCE')),('COUNTEREXAMPLE',dict(question='主办方为什么改地点'),'HOLD')])
variants(R+'03.05.RQ01',dict(kind='argument',passage='C',claim_line=1,counter_line=2,unknown_line=3,claim='增加晚间开放',counter='晚间人手不足',stance='不同意'),[('FORWARD',{},dict(claim=1,counter=1,external_truth='UNKNOWN',stance_scored=False)),('REVERSE',dict(counter_line=1),'HOLD'),('INTERVENTION',dict(stance='同意'),dict(claim=1,counter=1,external_truth='UNKNOWN',stance_scored=False)),('COUNTEREXAMPLE',dict(counter='晚间已经延长'),dict(claim=1,counter=0,external_truth='UNKNOWN',stance_scored=False))])
variants(R+'04.02.RQ01',dict(kind='confirm',prompt='约定周三九点见，请确认。',condition='INDEPENDENT_TEXT',response='好的，周三九点见。'),[('FORWARD',{},dict(goal=1,writing_proficiency='UNKNOWN')),('REVERSE',dict(response='好的，周四九点见。'),dict(goal=0,writing_proficiency='UNKNOWN')),('INTERVENTION',dict(response='确认，周三九点见。'),dict(goal=1,writing_proficiency='UNKNOWN')),('COUNTEREXAMPLE',dict(condition='AI_GENERATED'),'HOLD')])
v=['通知','周四十点开始。','下雨改在室内。']
variants(R+'04.03.RQ01',dict(kind='notice',segments=v),[('FORWARD',{},dict(required=3,organization=1,length_is_criterion=False,writing_proficiency='UNKNOWN')),('REVERSE',dict(segments=[v[0],v[2],v[1]]),dict(required=3,organization=0,length_is_criterion=False,writing_proficiency='UNKNOWN')),('INTERVENTION',dict(segments=v[:2]),dict(required=2,organization=0,length_is_criterion=False,writing_proficiency='UNKNOWN')),('COUNTEREXAMPLE',dict(segments=['通知','非常重要'*100]),dict(required=1,organization=0,length_is_criterion=False,writing_proficiency='UNKNOWN'))])
base=dict(kind='revision',draft='周四九点见。',revision='周四十点见。',draft_actor='SYNTHETIC-ZH',revision_actor='SYNTHETIC-ZH',assistance=False,draft_pin=dig('周四九点见。'),revision_pin=dig('周四十点见。'))
variants(R+'04.04.RQ01',base,[('FORWARD',{},dict(category='INDEPENDENT_FIXTURE_REVISION',independent=True,mastery='UNKNOWN')),('REVERSE',dict(revision_pin='0'*64),'HOLD'),('INTERVENTION',dict(assistance=True),dict(category='ASSISTED_OR_EXTERNAL',independent=False,mastery='UNKNOWN')),('COUNTEREXAMPLE',dict(revision_actor='AI'),dict(category='ASSISTED_OR_EXTERNAL',independent=False,mastery='UNKNOWN'))])
variants(R+'06.01.RQ01',dict(kind='modality',requested='READING',delivered='TEXT',hint=False),[('FORWARD',{},dict(status='INDEPENDENT_READING_FIXTURE',score=None)),('REVERSE',dict(requested='LISTENING'),dict(status='DEFER_LISTENING',score=None)),('INTERVENTION',dict(hint=True),dict(status='ASSISTED_READING',score=None)),('COUNTEREXAMPLE',dict(delivered='AUDIO'),'HOLD')])
# Token location is line2 of original material.
assert len(checks)==36
# H07 accepted source-only anchors, exact erratum and actual preserved PDF identity, no repeated visual claim.
gf=D/'g03-h07-gf-body/source-receipt.json';err=D/'g03-h07-gf-p3/erratum.json';a=load(gf);e=load(err)
pdf=Path('/tmp/learn-g03-h07-gf-source.jVCHAk/gf0025.pdf')
assert sha(pdf)==a['sha256'] and pdf.stat().st_size==a['bytes'] and e['prior_receipt_sha256']==sha(gf)
reuse=[]
for i,z in enumerate(e['corrected_receipt']['source_predicates']):
 reuse.append(dict(rq=z['requirement'],source_receipt_sha256=sha(gf),erratum_sha256=sha(err),pointer='/corrected_receipt/source_predicates/'+str(i),predicate_sha256=dig(z),statement=z['statement'],negative=z['negative'],prior_receipts=[7260556962,7260894703],disposition='PRIOR_SOURCE_ONLY_REUSE_PENDING_COUNT_ADOPTION',full=False))
save('results.json',dict(status='AUTHOR_PARTIAL_SOURCE_AND_METHOD_PENDING_INDEPENDENT_REVIEW',sources=sources,passages=passages,cases=checks,H07_source_reuse=reuse,source_fetch_holds=['Council of Europe reading/reception/portfolio HTTP403','ACTFL alternate WPT URL HTTP404'],source_rights='HOLD',actual_learner=False,full_RQ=0))
print('SOURCES',len(sources),'ANCHORS',sum(len(s['anchors']) for s in sources),'CASES',len(checks),'H07_REUSE',len(reuse))
