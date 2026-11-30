"""Actual bounded source predicates and original finite arithmetic, never listener evaluation."""
import json,hashlib,sys
from fractions import Fraction
from statistics import NormalDist
from pathlib import Path
from html.parser import HTMLParser
H=Path(__file__).resolve().parent;S=Path(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
class P(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.blocks=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,s):
  if not self.skip and s.strip():self.blocks.append(' '.join(s.split()))
sources={};tx={}
for key,n,h,c,doi,title in [
 ('ax','ax.html','b27a485c2f407e9d83699daca842681b7e92786e12a49fef073b9d19ee0a9910',907,'10.1186/s40862-026-00470-0','Cao and Xu (2026), Mandarin /a/ allophone discrimination'),
 ('id','vowels.html','c4c9a8ed16e4b191d3235f36a4e5bb7a4cd6151ed290a32f61860698cfc78b48',855,'10.1186/s40862-026-00394-9','Zhu and Lee (2026), Mandarin vowel identification')]:
 b=(S/n).read_bytes();assert sha(b)==h;p=P();p.feed(b.decode());assert len(p.blocks)==c
 sources[key]=dict(url='https://link.springer.com/article/'+doi,doi=doi,title=title,bytes=len(b),sha256=h,blocks=c,rights='HOLD_CONSULT_ONLY');tx[key]=p.blocks
anchors={}
def anchor(id,key,indices,phrases):
 t=' '.join(tx[key][i] for i in indices);assert all(p in t for p in phrases),(id,[p for p in phrases if p not in t])
 anchors[id]=dict(source=key,blocks=indices,sha256=sha(t.encode()),characters=len(t),verified_predicates=len(phrases))
anchor('ax_sample','ax',[42,162],['Forty-eight beginning learners','12 L1 backgrounds','four participants','Trial order was randomised'])
anchor('ax_design','ax',[291,294,298,316],['Six seven-step continua','seven same trials','ten two-step different trials','102 experimental trials','250 ms','500-ms interstimulus interval','No corrective feedback was provided during the experimental trials','No L1 phoneme labels'])
anchor('ax_pretest','ax',[304,305,306,307,312],['24 native speakers','no more than 5%','naturalness','Same-trial accuracy','two-step separation'])
anchor('ax_metrics','ax',list(range(323,340)),['A hit was defined','a false alarm was defined','same synthesised stimulus','loglinear correction','h+0.5','f+0.5','N}_{D}+1','N}_{S}+1'])
anchor('ax_counts','ax',[361],['4,896 trials','23 anticipatory','4,873 trials','48 timeouts','4,825 trials','89.1%','76.0%'])
anchor('id_sample','id',[288,290,292],['19 Mandarin learners','11 inexperienced','8 experienced','10 native Mandarin speakers','54 Mandarin vowel stimuli'])
anchor('id_design','id',[296,298,301,307],['54 randomly ordered tokens once each','Guessing was encouraged','1566 trials','numbers on a row','identified times/total number of responses'])
anchor('id_direction','id',[312],['42.4%','28.3%','no statistically significant perceptual asymmetry'])
# Actual source counts and finite project arithmetic. No actual raw trial records.
assert 6*(7+10)==102 and 48*102==4896 and 4896-23==4873 and 4873-48==4825 and (11+8+10)*54==1566
def stats(x):
 if type(x)is not dict or set(x)!= {'mode','different','same','hits','false_alarms'} or x['mode']!='SYNTHETIC_CONTINGENCY_TABLE':return 'HOLD'
 d,s,h,f=(x[k] for k in ('different','same','hits','false_alarms'))
 if not all(type(v)is int for v in (d,s,h,f)) or not(1<=d<=10000 and 1<=s<=10000 and 0<=h<=d and 0<=f<=s):return 'HOLD'
 hr=Fraction(h,d);fr=Fraction(f,s);hc=Fraction(2*h+1,2*(d+1));fc=Fraction(2*f+1,2*(s+1))
 rat=lambda a:[a.numerator,a.denominator]
 return dict(hit_rate=rat(hr),false_alarm_rate=rat(fr),corrected_hit=rat(hc),corrected_false_alarm=rat(fc),d_prime=round(NormalDist().inv_cdf(float(hc))-NormalDist().inv_cdf(float(fc)),9),evidence='SYNTHETIC_STATISTICS_ONLY',listening='NOT_ESTABLISHED',mastery='UNKNOWN')
checks=[]
b=dict(mode='SYNTHETIC_CONTINGENCY_TABLE',different=10,same=7,hits=8,false_alarms=2)
def ck(id,x,expected):
 a=stats(x)
 if type(expected)is dict:
  assert all(a[k]==v for k,v in expected.items()),(id,a,expected)
  assert a['listening']=='NOT_ESTABLISHED' and a['mastery']=='UNKNOWN'
 else:assert a==expected
 checks.append(dict(id=id,input=x,expected_subset=expected,actual=a,passed=True))
ck('interior',b,dict(hit_rate=[4,5],false_alarm_rate=[2,7],corrected_hit=[17,22],corrected_false_alarm=[5,16]))
ck('perfect',dict(b,hits=10,false_alarms=0),dict(corrected_hit=[21,22],corrected_false_alarm=[1,16]))
ck('all-different',dict(b,hits=10,false_alarms=7),dict(hit_rate=[1,1],false_alarm_rate=[1,1],corrected_hit=[21,22],corrected_false_alarm=[15,16]))
ck('all-same',dict(b,hits=0,false_alarms=0),dict(hit_rate=[0,1],false_alarm_rate=[0,1],corrected_hit=[1,22],corrected_false_alarm=[1,16]))
ck('equal-balanced',dict(b,different=8,same=8,hits=4,false_alarms=4),dict(d_prime=0.0))
ck('reverse-balanced',dict(b,different=8,same=8,hits=0,false_alarms=8),dict(corrected_hit=[1,18],corrected_false_alarm=[17,18]))
for id,k in [('wrong-mode',{'mode':'ACTUAL_LISTENER'}),('no-audio',{'mode':'TEXT_ONLY'}),('bool',{'hits':True}),('float',{'hits':8.0}),('missing-denom',{'same':0}),('bad-hits',{'hits':11}),('bad-fa',{'false_alarms':8}),('negative',{'hits':-1}),('over-cap',{'different':10001}),('extra',{'authority':'APPROVED'})]:ck(id,dict(b,**k),'HOLD')
x=dict(b);del x['same'];ck('missing-key',x,'HOLD')
out=dict(status='AUTHOR_SOURCE_AND_FINITE_METHOD_PENDING_REVIEW',sources=sources,anchors=anchors,source_count_reconciliation=dict(ax_planned=4896,ax_descriptive=4873,ax_valid_response=4825,id_trials=1566,raw_trial_records=False),checks=checks,actual_audio=False,actual_listener=False,full='NOT_GRANTED',active_premise='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SOURCES',len(sources),'ANCHORS',len(anchors),'PREDICATES',sum(z['verified_predicates'] for z in anchors.values()),'FINITE_CHECKS',len(checks))
