"""Exact institutional abstract, bounded pragmatic evidence; not full paper or individual prediction."""
import json,hashlib,sys
from pathlib import Path
from html.parser import HTMLParser
H=Path(__file__).resolve().parent;S=Path(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
class P(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.blocks=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,s):
  if not self.skip and s.strip():self.blocks.append(' '.join(s.split()))
b=(S/'apology.html').read_bytes();assert len(b)==57979 and sha(b)=='882b07461f92ece88718192f175f9d4ac95d5ff3a0f48a8d535c20d2925ee6ed'
p=P();p.feed(b.decode());assert len(p.blocks)==211
assert any('10.1558/eap.38215' in t for t in p.blocks)
t=p.blocks[29]
needles=['40 participants from northern Mainland China and 34 from Taipei','oral discourse completion task','similar sequence of strategies','significantly greater number of strategies','Gender differences were observed in the apologies produced by Taiwan speakers','interaction effect of power relation and region','no interaction effect of power relation and gender','effect of severity of offence was not clear']
assert all(x in t for x in needles)
assert all(x in p.blocks[169] for x in needles)
source=dict(url='https://experts.illinois.edu/en/publications/intra-lingual-pragmatic-variation-in-mandarin-chinese-apologies-i/',sha256=sha(b),bytes=len(b),doi='10.1558/eap.38215',year=2019,authors='Su, Y.; Chang, Y.',scope='Institutional publication abstract only; no full article, transcripts, effect sizes or current population inference.',rights='HOLD',normalized_blocks=len(p.blocks))
anchors=[dict(block=i,text_sha256=sha(p.blocks[i].encode()),chars=len(p.blocks[i]),scope='ABSTRACT_OR_BIBLIOGRAPHIC_REPEAT') for i in (29,169)]
facts=dict(sample_north_mainland=40,sample_taipei=34,method='ORAL_DISCOURSE_COMPLETION_TASK',publication_year=2019,results=['SIMILAR_STRATEGY_SEQUENCE_AND_CONTEXT_PREFERENCES','MAINLAND_SAMPLE_MORE_STRATEGIES','TAIPEI_SAMPLE_GENDER_DIFFERENCE_IFID','POWER_RELATION_REGION_INTERACTION','POWER_RELATION_GENDER_INTERACTION_NOT_FOUND','OFFENCE_SEVERITY_EFFECT_UNCLEAR'],limitations=['NOT_NATURAL_CONVERSATION_CORPUS','NOT_CURRENT_OR_ALL_REGIONS','NO_INDIVIDUAL_NORM_OR_PREDICTION','NO_EFFECT_SIZE_OR_RAW_RESPONSES'])
assert facts['sample_north_mainland']+facts['sample_taipei']==74
out=dict(status='AUTHOR_SOURCE_ONLY_CANDIDATE_PENDING_REVIEW',source=source,anchors=anchors,facts=facts,rq='H05.05.03.RQ01',full='NOT_GRANTED',active_premise='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('ABSTRACT',74,'PARTICIPANTS',len(anchors),'EXACT_LOCATORS',len(needles),'SOURCE_PREDICATES')
