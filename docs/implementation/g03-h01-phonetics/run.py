"""H01 fixed source, transcription and acoustic observations; not speech classification."""
import hashlib,io,json,re,subprocess,sys,unicodedata
from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image
import numpy as np,parselmouth as pm
H=Path(__file__).resolve().parent
def hs(x):return hashlib.sha256(x).hexdigest()
def sha(p):return hs(Path(p).read_bytes())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hs(canon(x).encode())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def strict(x,keys):return type(x)is dict and set(x)==set(keys)
PINS={'lee-zee.pdf':'fbfca75de9c066825c6b94fffa5718b63976cdcb760fea62c1650971fb0edddf','scheme.html':'11df18f4195a590b5f0b5225ffbcfe4938e4c15b97e57891dcaac97697e056f8','scheme.pdf':'8b834d15c7456ce5def7b2c8c0d88cb7ed6ddd61db7b8ea508f9314a6c3edfa9','pinyin.pdf':'850ee681d2d01ff6f0683c642b734f30d4a8712766513c86d797adda5a3c3712','audio-readme.md':'926e19eea6f4935af7c1ca11b7f206b0cb2efe99847ff51c8067db84636439ad'}
AUDIO={'ba1':'7130b5cadc1c890e3795fb877749ba3eedaa54efca989ce6c857637fb2378637','ba2':'495e13eb10477711c148e71559f693e93dd7d8ab4bea246b589689969c8a2ecb','ba3':'de392ab460800aef910539409e2feab0bcdd8e6201d51dc465db7ff74770dd1d','ba4':'84dacefee66455ce86eb7782f919d37669858b00eed8959a0ae4da9fc6c5a220','da1':'aa93315239346fa7674294cd3066a673a0f4aec640bf8fab6c83e55f06c42533','ma1':'6a3194446f891fceb224d2a2497c284203566a2859cc7e0ac2fe4060be69ec3f','ma2':'d5a70e8c3970a93af83d63c64848e387f00f73f0a99f6390fc4b3ed27ee1ad22','ma3':'43facf87d5b0c09c132f80dc2ed44f7dfc8821588594a318f962c01f02b65fc9','ma4':'f5bcdc8c05cd3db9b002b51a2455777e1ae73234650e2e478bd36ce0f99be29b','mai3':'f210f267f27a8ef835629894cbdf816b970ffcee32daa4fdbcebded93047bea2','mai4':'67d2bb2f312d05e99da960f096c20e35caec31d0fc3dc63cfd65b41a5ba2fd65','pa1':'021c2544b6e86cd8fd90573cf729afbac63dedf76a9f022369f31b97608ee6e9','ta1':'e6f740824be02eb03a35ff08ff4973fd3c4ac1cb38ae9511d3566564e9791aab'}
# Limited manually transcribed feature categories from Lee & Zee p109/111; pinyin associations are author examples.
FEAT={'b':('p','bilabial','plosive',False),'p':('pʰ','bilabial','plosive',True),'d':('t','denti_alveolar','plosive',False),'t':('tʰ','denti_alveolar','plosive',True),'g':('k','velar','plosive',False),'k':('kʰ','velar','plosive',True),'m':('m','bilabial','nasal',None),'n':('n','denti_alveolar','nasal',None),'f':('f','labiodental','fricative',None),'h':('x','velar','fricative',None)}
# Source scheme pp298–299 selected spellings, not a universal pinyin parser.
SPELL=[('','i','yi'),('','ia','ya'),('','u','wu'),('','ua','wa'),('','ü','yu'),('','üe','yue'),('j','ü','ju'),('q','ü','qu'),('x','ü','xu'),('n','ü','nü'),('l','ü','lü'),('n','iou','niu'),('g','uei','gui'),('l','uen','lun')]
TONE={'ba1':'bā','ba2':'bá','ba3':'bǎ','ba4':'bà','ma1':'mā','ma2':'má','ma3':'mǎ','ma4':'mà','mai3':'mǎi','mai4':'mài','ma0':'ma'}
def main():
 src=Path(sys.argv[1]);assert all(sha(src/f)==v for f,v in PINS.items());assert all(sha(src/(k+'.mp3'))==v for k,v in AUDIO.items())
 assert pm.__version__=='0.4.6' and pm.PRAAT_VERSION=='6.1.38' and np.__version__=='2.2.6'
 ff=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0];assert ff.startswith('ffmpeg version n9.0.1-30-g9258bacca5-20260915')
 pages=[];anchors=[]
 docs={}
 for f,ids,n in [('lee-zee.pdf',[0,1,2,3],4),('scheme.pdf',[3,4],5),('pinyin.pdf',[12,13,14],16)]:
  d=pdfium.PdfDocument(src/f);assert len(d)==n;docs[f]=d
  for i in ids:
   t=d[i].get_textpage().get_text_bounded();b=io.BytesIO();d[i].render(scale=.85).to_pil().convert('RGB').save(b,format='JPEG',quality=65)
   pages.append(dict(file=f,page_index=i,text_sha256=hs(t.encode()),render_sha256=hs(b.getvalue()),embedded_text_length=len(t),visual_scope='AUTHOR_VISUAL_READ' if f!='lee-zee.pdf' or i<3 else 'TEXT_READ_ONLY'))
 for i,vals in {0:['Standard Chinese (Beijing)','educated younger generation in Beijing','25-year-old female graduate student','Bilabial Labiodental Dental Alveolar Post-alveolar Palatal Velar','Plosive p ph t th k kh'],1:['Tones (citation forms)','mid to high rising','mid to low to mid dipping','high to low falling'],2:['occur only before [i] or [y]','occurs only in syllable-final position','er-hua refers to suffixation','the nasal ending is deleted','pitch value for the neutral tone varies'],3:['the native speakers of Beijing','there are no retroflex sounds in their speech']}.items():
  t=' '.join(docs['lee-zee.pdf'][i].get_textpage().get_text_bounded().split())
  for v in vals:assert v in t,(i,v);anchors.append(dict(page=i,anchor_sha256=hs(v.encode())))
 read=' '.join((src/'audio-readme.md').read_text().split());assert 'Chen Wang, CC-by-sa' in read and 'Nicolas Vion' in read and 'copies of cmn-*1.mp3' in read
 # Independent label authentication is not established. Raw source files and PCM are not committed.
 acoustic={}
 def track(raw,floor,ceil):
  x=np.frombuffer(raw,dtype='<i2').astype(np.float64)/32768
  s=pm.Sound(x,16000);p=s.to_pitch_ac(time_step=.01,pitch_floor=floor,pitch_ceiling=ceil)
  fs=p.selected_array['frequency'];frames=[[round(float(t),6),round(float(v),3) if v>0 else None] for t,v in zip(p.xs(),fs)]
  u=fs[fs>0];parts=np.array_split(u,3)
  return dict(floor=floor,ceiling=ceil,frame_count=len(fs),voiced_count=len(u),voiced_thirds_median_hz=[round(float(np.median(a)),2) if len(a) else None for a in parts],frames=frames,median_hz=round(float(np.median(u)),2) if len(u) else None)
 for k,h in AUDIO.items():
  raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(src/(k+'.mp3')),'-ac','1','-ar','16000','-f','s16le','-'])
  assert len(raw)%2==0 and raw
  x=np.frombuffer(raw,dtype='<i2');a=track(raw,75,500);b=track(raw,100,400)
  assert a['voiced_count']>=15 and b['voiced_count']>=15
  acoustic[k]=dict(source_label=k,mp3_sha256=h,pcm_sha256=hs(raw),samples=len(x),duration_ms=round(len(x)*1000/16000,3),sample_rate=16000,peak_abs=int(np.max(np.abs(x.astype(np.int32)))),tracks=[a,b],label_authentication='SOURCE_DECLARED_ONLY',rights='HOLD_VERSION_UNSPECIFIED_CC_BY_SA')
 # Synthetic calibration verifies pitch units, not real speech labels.
 for hz in [150,250,320]:
  t=np.arange(16000)/16000;raw=np.rint(np.sin(2*np.pi*hz*t)*10000).astype('<i2').tobytes();z=track(raw,75,500)
  assert abs(z['median_hz']-hz)<1
  acoustic['SYNTH_'+str(hz)]=dict(pcm_sha256=hs(raw),tracks=[z],label_authentication='SYNTHETIC_SINE_NOT_SPEECH',frequency_hz=hz)
 def feature(x):
  if type(x)is not str or x not in FEAT:return 'HOLD'
  return dict(zip(('ipa','place','manner','aspirated'),FEAT[x]),source_scope='ILLUSTRATED_BEIJING_STYLE',actual_speech='NOT_ASSESSED')
 def reverse_feature(x):
  if not strict(x,['place','manner']) or type(x['place'])is not str or type(x['manner'])is not str:return 'HOLD'
  return sorted(k for k,v in FEAT.items() if v[1]==x['place'] and v[2]==x['manner'])
 def contrast(x):
  if not strict(x,['a','b']):return 'HOLD'
  a,b=feature(x['a']),feature(x['b'])
  if type(a)is not dict or type(b)is not dict:return 'HOLD'
  return dict(changed=[k for k in ('ipa','place','manner','aspirated') if a[k]!=b[k]],actual_voicing='NOT_MEASURED',vot='NOT_MEASURED')
 def acoustic_ref(x):
  if not strict(x,['label','floor','ceiling']) or type(x['label'])is not str or x['label'] not in acoustic or x['label'].startswith('SYNTH_') or type(x['floor'])is not int or type(x['ceiling'])is not int:return 'HOLD'
  a=acoustic[x['label']];s=next((v for v in a['tracks'] if (v['floor'],v['ceiling'])==(x['floor'],x['ceiling'])),None)
  if s is None:return 'HOLD'
  return dict(label=x['label'],pcm_sha256=a['pcm_sha256'],duration_ms=a['duration_ms'],voiced_count=s['voiced_count'],voiced_thirds_median_hz=s['voiced_thirds_median_hz'],track_sha256=dig(s),formants='NOT_MEASURED',vot='NOT_MEASURED',phonetic_label='NOT_VERIFIED')
 def tone_acoustic_pair(x):
  if not strict(x,['a','b']) or any(type(x[k])is not str or x[k] not in AUDIO for k in x):return 'HOLD'
  a,b=x['a'],x['b']
  if a==b or a[:-1]!=b[:-1] or a[-1]==b[-1]:return 'HOLD'
  u,v=acoustic[a],acoustic[b]
  return dict(before_label=a,after_label=b,before_pcm=u['pcm_sha256'],after_pcm=v['pcm_sha256'],before_track=dig(u['tracks'][0]),after_track=dig(v['tracks'][0]),before_medians=u['tracks'][0]['voiced_thirds_median_hz'],after_medians=v['tracks'][0]['voiced_thirds_median_hz'],same_pinyin_segment=True,causal_effect='NOT_ESTABLISHED',tone_verification='NOT_PERFORMED')
 def acoustic_reverse(x):
  if type(x)is not str or re.fullmatch('[0-9a-f]{64}',x) is None:return 'HOLD'
  return sorted(k for k,v in acoustic.items() if not k.startswith('SYNTH_') and v['pcm_sha256']==x)
 def spell(x):
  if not strict(x,['initial','final']) or any(type(x[k])is not str for k in x):return 'HOLD'
  return next((s for i,f,s in SPELL if (i,f)==(x['initial'],x['final'])),'HOLD')
 def unspell(x):
  if type(x)is not str:return 'HOLD'
  return [dict(initial=i,final=f) for i,f,s in SPELL if s==x]
 def compatible(x):
  if not strict(x,['segment','following']) or type(x['segment'])is not str or type(x['following'])is not str:return 'HOLD'
  if x['segment'] not in ('ɕ','tɕ','tɕʰ') or x['following'] not in ('i','y','a','u'):return 'HOLD'
  return dict(source_constraint_satisfied=x['following'] in ('i','y'),syllable_legal='NOT_ESTABLISHED')
 def compat_reverse(x):
  if type(x)is not str or x not in ('i','y','a','u'):return 'HOLD'
  return ['ɕ','tɕ','tɕʰ'] if x in ('i','y') else []
 def label_pair(x):
  if not strict(x,['a','b']) or any(type(x[k])is not str or x[k] not in AUDIO for k in x):return 'HOLD'
  a,b=x['a'],x['b'];return dict(same_pinyin_segment=a[:-1]==b[:-1],same_tone_label=a[-1]==b[-1],source_label_only=True,actual_perception='NOT_MEASURED')
 def by_segment(x):
  if type(x)is not str:return 'HOLD'
  return sorted(k for k in AUDIO if k[:-1]==x)
 def tone_mark(x):
  if type(x)is not str:return 'HOLD'
  return TONE.get(x,'HOLD')
 def tone_reverse(x):
  if type(x)is not str:return 'HOLD'
  return sorted(k for k,v in TONE.items() if v==unicodedata.normalize('NFC',x))
 def pinyin_role(x):
  if not strict(x,['spelling','role']) or type(x['spelling'])is not str or x['role'] not in ('ORTHOGRAPHY','IPA'):return 'HOLD'
  if x['role']=='IPA':return 'HOLD'
  return unspell(x['spelling'])
 # Only source statement about endings, not a predictive rhotacization engine.
 def erhua(x):
  if type(x)is not str or x not in ('n','ŋ','OTHER'):return 'HOLD'
  return {'n':dict(nasal_coda_deleted=True,nasalized_rhyme='NOT_SPECIFIED_BY_THIS_RULE',exact_output='NOT_INFERRED'),'ŋ':dict(nasal_coda_deleted=True,nasalized_rhyme=True,exact_output='NOT_INFERRED'),'OTHER':'HOLD'}[x]
 def erhua_reverse(x):
  if type(x)is not bool:return 'HOLD'
  return ['ŋ'] if x else [] # only explicitly stated nasalization, absence is not negation
 ORTH=[('一 天','GENERAL','yī tiān'),('一 天','TEACHING_SANDHI','yì tiān'),('不 对','GENERAL','bù duì'),('不 对','TEACHING_SANDHI','bú duì'),('句首 春天','SENTENCE_START','Chūntiān'),('北京','PROPER_NAME','Běijīng'),('清楚','GENERAL','qīngchu')]
 def orth(x):
  if not strict(x,['text','mode']) or any(type(x[k])is not str for k in x):return 'HOLD'
  return next((v for t,m,v in ORTH if (t,m)==(x['text'],x['mode'])),'HOLD')
 def orth_reverse(x):
  if type(x)is not str:return 'HOLD'
  return [dict(text=t,mode=m) for t,m,v in ORTH if v==x]
 cases=[]
 def check(q,v,fn,x,y):
  a=fn(x);assert canon(a)==canon(y),(q,v,a,y)
  cases.append(dict(id='H01.'+q+'.RQ01.'+v,rq='H01.'+q+'.RQ01',view=v,input=x,input_sha256=dig(x),actual=a,author_expected=y,passed=True))
 def fe(ipa,place,manner,asp):return dict(ipa=ipa,place=place,manner=manner,aspirated=asp,source_scope='ILLUSTRATED_BEIJING_STYLE',actual_speech='NOT_ASSESSED')
 def ct(ch):return dict(changed=ch,actual_voicing='NOT_MEASURED',vot='NOT_MEASURED')
 def pair(a,b):return dict(a=a,b=b)
 def lp(s,t):return dict(same_pinyin_segment=s,same_tone_label=t,source_label_only=True,actual_perception='NOT_MEASURED')
 def sp(i,f):return dict(initial=i,final=f)
 def ar(k,f=75,c=500):return dict(label=k,floor=f,ceiling=c)
 def ae(k,j=0):
  a=acoustic[k];z=a['tracks'][j];return dict(label=k,pcm_sha256=a['pcm_sha256'],duration_ms=a['duration_ms'],voiced_count=z['voiced_count'],voiced_thirds_median_hz=z['voiced_thirds_median_hz'],track_sha256=dig(z),formants='NOT_MEASURED',vot='NOT_MEASURED',phonetic_label='NOT_VERIFIED')
 q='01.01';check(q,'FORWARD',feature,'b',fe('p','bilabial','plosive',False));check(q,'REVERSE',reverse_feature,dict(place='bilabial',manner='plosive'),['b','p']);check(q,'INTERVENTION',contrast,pair('b','d'),ct(['ipa','place']));check(q,'COUNTEREXAMPLE',contrast,pair('b','m'),ct(['ipa','manner','aspirated']));check(q,'UNKNOWN',feature,'r','HOLD')
 q='01.02';check(q,'FORWARD',feature,'p',fe('pʰ','bilabial','plosive',True));check(q,'REVERSE',reverse_feature,dict(place='denti_alveolar',manner='plosive'),['d','t']);check(q,'INTERVENTION',contrast,pair('b','p'),ct(['ipa','aspirated']));check(q,'COUNTEREXAMPLE',contrast,pair('p','t'),ct(['ipa','place']));check(q,'MALFORMED',contrast,pair('b',1),'HOLD')
 q='01.03';check(q,'FORWARD',acoustic_ref,ar('mai3'),ae('mai3'));check(q,'REVERSE',acoustic_reverse,acoustic['mai3']['pcm_sha256'],['mai3']);check(q,'INTERVENTION',acoustic_ref,ar('mai3',100,400),ae('mai3',1));check(q,'COUNTEREXAMPLE',acoustic_ref,ar('mai3',75,800),'HOLD')
 for k in AUDIO:check(q,'AUDIO_'+k,acoustic_ref,ar(k),ae(k))
 check(q,'UNKNOWN',acoustic_ref,ar('SYNTH_250'),'HOLD')
 q='02.02';check(q,'FORWARD',spell,sp('j','ü'),'ju');check(q,'REVERSE',unspell,'niu',[sp('n','iou')]);check(q,'INTERVENTION',spell,sp('n','ü'),'nü');check(q,'COUNTEREXAMPLE',spell,sp('j','u'),'HOLD')
 for i,f,s in SPELL:check(q,'SOURCE_'+s,spell,sp(i,f),s)
 q='02.03';check(q,'FORWARD',compatible,dict(segment='tɕ',following='y'),dict(source_constraint_satisfied=True,syllable_legal='NOT_ESTABLISHED'));check(q,'REVERSE',compat_reverse,'i',['ɕ','tɕ','tɕʰ']);check(q,'INTERVENTION',compatible,dict(segment='tɕ',following='a'),dict(source_constraint_satisfied=False,syllable_legal='NOT_ESTABLISHED'));check(q,'COUNTEREXAMPLE',compatible,dict(segment='k',following='i'),'HOLD')
 q='02.04';check(q,'FORWARD',label_pair,pair('ba1','pa1'),lp(False,True));check(q,'REVERSE',by_segment,'ba',['ba1','ba2','ba3','ba4']);check(q,'INTERVENTION',label_pair,pair('ba1','ba4'),lp(True,False));check(q,'COUNTEREXAMPLE',contrast,pair('b','t'),ct(['ipa','place','aspirated']))
 q='03.01';check(q,'FORWARD',label_pair,pair('mai3','mai4'),lp(True,False));check(q,'REVERSE',by_segment,'mai',['mai3','mai4']);check(q,'INTERVENTION',tone_acoustic_pair,pair('mai3','mai4'),dict(before_label='mai3',after_label='mai4',before_pcm=acoustic['mai3']['pcm_sha256'],after_pcm=acoustic['mai4']['pcm_sha256'],before_track=dig(acoustic['mai3']['tracks'][0]),after_track=dig(acoustic['mai4']['tracks'][0]),before_medians=[212.65,158.14,185.23],after_medians=[274.89,243.32,268.68],same_pinyin_segment=True,causal_effect='NOT_ESTABLISHED',tone_verification='NOT_PERFORMED'));check(q,'COUNTEREXAMPLE',label_pair,pair('mai3','ma3'),lp(False,True))
 check(q,'DIFFERENT_SEGMENT',tone_acoustic_pair,pair('mai3','ma4'),'HOLD');check(q,'IDENTICAL',tone_acoustic_pair,pair('mai3','mai3'),'HOLD')
 q='03.03';check(q,'FORWARD',tone_mark,'ma0','ma');check(q,'REVERSE',tone_reverse,'mǎ',['ma3']);check(q,'INTERVENTION',tone_mark,'ma3','mǎ');check(q,'COUNTEREXAMPLE',tone_mark,'ma5','HOLD')
 q='04.03';check(q,'FORWARD',erhua,'n',dict(nasal_coda_deleted=True,nasalized_rhyme='NOT_SPECIFIED_BY_THIS_RULE',exact_output='NOT_INFERRED'));check(q,'REVERSE',erhua_reverse,True,['ŋ']);check(q,'INTERVENTION',erhua,'ŋ',dict(nasal_coda_deleted=True,nasalized_rhyme=True,exact_output='NOT_INFERRED'));check(q,'COUNTEREXAMPLE',erhua,'OTHER','HOLD')
 q='05.01';check(q,'FORWARD',orth,dict(text='一 天',mode='GENERAL'),'yī tiān');check(q,'REVERSE',orth_reverse,'bú duì',[dict(text='不 对',mode='TEACHING_SANDHI')]);check(q,'INTERVENTION',orth,dict(text='一 天',mode='TEACHING_SANDHI'),'yì tiān');check(q,'COUNTEREXAMPLE',orth,dict(text='清楚',mode='CERTIFY_PRONUNCIATION'),'HOLD')
 for t,m,s in ORTH:check(q,'SOURCE_'+str(ORTH.index((t,m,s))),orth,dict(text=t,mode=m),s)
 q='05.03';check(q,'FORWARD',pinyin_role,dict(spelling='yu',role='ORTHOGRAPHY'),[sp('','ü')]);check(q,'REVERSE',spell,sp('','ü'),'yu');check(q,'INTERVENTION',pinyin_role,dict(spelling='yu',role='IPA'),'HOLD');check(q,'COUNTEREXAMPLE',pinyin_role,dict(spelling='nü',role='ORTHOGRAPHY'),[sp('n','ü')])
 assert len({x['id'] for x in cases})==len(cases)
 # Explicit prior P3 erratum: preserve original pinned artifact rather than mutate.
 old=H.parent/'g03-h02-norm/results.json';assert sha(old)=='5c48922063e7873eba643fb018c0525995fce0df6c6883a67ef3761b7089c52d'
 d=json.loads(old.read_text());v=d['list_manual_observations'][1]['predicates'];i=v.index('section8_order_GB13000_1_stroke_order')
 save(H/'h02-erratum.json',dict(prior_sha256=sha(old),pointer='/list_manual_observations/1/predicates/'+str(i),old=v[i],replacement='section8_character_sorting_GB13000_1_stroke_sequence',meaning='字序（笔画序），不是字内书写笔顺',prior_review_comment=7261768395,status='APPEND_ONLY_PENDING_DELTA_REVIEW'))
 sources=[dict(id='LEE_ZEE_2003',url='https://doi.org/10.1017/S0025100303001208',sha256=PINS['lee-zee.pdf'],rights='HOLD_CONSULT_ONLY'),dict(id='PINYIN_1958',url='https://www.moe.gov.cn/ewebeditor/uploadfile/2015/03/02/20150302165814246.pdf',files={f:PINS[f] for f in ('scheme.html','scheme.pdf')},rights='HOLD'),dict(id='GBT16159_2012',url='https://www.moe.gov.cn/ewebeditor/uploadfile/2015/01/13/20150113091717604.pdf',sha256=PINS['pinyin.pdf'],rights='HOLD'),dict(id='AUDIO_CMN',url='https://github.com/hugolpz/audio-cmn/tree/f759a0f18f27690742957619e1248ed91e9b3f2c/64k/syllabs',readme_sha256=PINS['audio-readme.md'],audio_sha256=AUDIO,rights='CC_BY_SA_DECLARED_VERSION_UNSPECIFIED_RELEASE_HOLD')]
 save(H/'results.json',dict(sources=sources,pages=pages,anchors=anchors,features=FEAT,spellings=SPELL,tone_marks=TONE,orthographic_examples=ORTH,acoustic=acoustic,cases=cases,measurement=dict(ffmpeg=ff,praat=pm.PRAAT_VERSION,parselmouth=pm.__version__,numpy=np.__version__,frame_step_s=.01,decoded_sample_rate=16000,summary='three equal groups of nonzero pitch frames, not time thirds',boundaries='no vowel segmentation or VOT/formant estimate',rights='HOLD'),scope='FINITE_SOURCE_AND_ACOUSTIC_METHODS_NOT_HUMAN_PHONETIC_ADMISSION',full_rq_added=0))
 print('PAGES',len(pages),'ANCHORS',len(anchors),'AUDIO',len(AUDIO),'SYNTH',3,'CASES',len(cases))
if __name__=='__main__':main()
