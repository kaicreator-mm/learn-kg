"""Finite official stroke-table and regional font evidence. No actual handwriting diagnosis."""
import hashlib,io,json,re,sys,zipfile
from html.parser import HTMLParser
from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageDraw,ImageFont,features
import PIL,fontTools
from fontTools.ttLib import TTFont
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hs(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hs(canon(x).encode())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def select(x,fields):return type(x)is dict and set(x)==set(fields)
PINS={'gf0023.pdf':'0ff0890afc34c5e486edeebafb05350dec69a7bf0d1d75044d7d3f7b722ec3d0','gfpage.html':'c3471ff1f5931948fe73b7b2e379a41cb9183844c45050cc81b6c8ebab70e1fc','list.html':'857a2233777ff736e443ec513d0269f8f2ee3f27ba74368f16e5f45c1150b085','list.zip':'45e2f58fc19260a0f578de3ff5e273c4d4e6b4bcdd9a1580059e191ab3c9bee3','list.pdf':'af85c706a53d3b3bbad818bcce7415ac9a2284ea14f79fe7f54ce1248a7bdac9','ch18.html':'77c5b9bdd69cd7fff379e7f2c0e5d6e464aa54e0d10eb616f82b6a25d5e5c885','ch24.html':'0ba24c852f0e5c818886df66eb38f34dd945bc3e405ade6599fd41c8eaf1d24b','sc.otf':'2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b','jp.otf':'68a3fc98800b2a27b371f2fb79991daf3633bd89309d4ffaa6946fd587f375b5','noto-license.txt':'6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2'}
SAMPLE={'木':(11,4,'1234','0087','06728'),'水':(13,4,'2534','0117','06C34'),'永':(23,5,'45534','0324','06C38'),'回':(29,6,'252511','0438','056DE'),'买':(38,6,'544134','0588','04E70'),'青':(62,8,'11212511','0947','09752'),'林':(72,8,'12341234','1018','06797'),'卖':(75,8,'12544134','1042','05356')}
class T(HTMLParser):
 def __init__(self):super().__init__();self.a=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('style','script'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('style','script'):self.skip=max(0,self.skip-1)
 def handle_data(self,s):
  if not self.skip:self.a.append(s)
def html(p):
 t=T();t.feed(p.read_text());return ' '.join(' '.join(t.a).split())
def main():
 src=Path(sys.argv[1]);assert all(sha(src/f)==v for f,v in PINS.items())
 assert PIL.__version__=='11.3.0' and features.version('freetype2')=='2.13.3' and str(pdfium.PYPDFIUM_INFO)=='4.30.0' and fontTools.__version__=='4.60.1'
 assert 'W020210318300204215237.pdf' in (src/'gfpage.html').read_text() and 'other98742.zip' in (src/'list.html').read_text()
 with zipfile.ZipFile(src/'list.zip') as z:
  ns=z.namelist();assert len(ns)==1 and hs(z.read(ns[0]))==PINS['list.pdf']
 gf=pdfium.PdfDocument(src/'gf0023.pdf');ls=pdfium.PdfDocument(src/'list.pdf');assert len(gf)==581 and len(ls)==137
 def raw(d,i):return d[i].get_textpage().get_text_bounded()
 def render(d,i):
  b=io.BytesIO();d[i].render(scale=.85).to_pil().convert('RGB').save(b,format='JPEG',quality=65);return hs(b.getvalue())
 pages=[]
 for i in [0,6,7]+sorted({v[0] for v in SAMPLE.values()}):
  pages.append(dict(file='gf0023.pdf',page_index=i,embedded_text_sha256=hs(raw(gf,i).encode()),render_sha256=render(gf,i),visual_scope='AUTHOR_VISUAL_TABLE_LAYOUT_AND_WOOD_ROW' if i==11 else 'TEXT_AND_RENDER_PIN_ONLY'))
 for i in (0,4,5,6):
  assert not raw(ls,i).strip()
  pages.append(dict(file='list.pdf',page_index=i,embedded_text_sha256=hs(raw(ls,i).encode()),render_sha256=render(ls,i),visual_scope='AUTHOR_VISUAL_COVER_OR_DESCRIPTION_PAGE_ONLY'))
 ga={0:['GF 0023－2020','2020－11－23 发布','2021－03－01 实施','仅供查阅'],6:['8105 个汉字的笔顺规范','汉字信息处理、出版印刷、辞书编纂','横（一）、竖（丨）、撇（丿）','五种主笔'],7:['笔画的次序和方向','笔画之间的位置关系、比例关系','本表的字形依据《通用规范汉字表》确定','同时保留《通用规范汉字表》的分级序号','序号 1、2、3、4、5 表示']}
 anchors=[]
 for i,vals in ga.items():
  text=' '.join(raw(gf,i).split())
  for v in vals:assert v in text,(i,v);anchors.append(dict(file='gf0023.pdf',page_index=i,anchor_sha256=hs(v.encode())))
 for f,vals in [('ch18.html',['There may be a wide variation in the glyphs used in different countries and for different applications.','The most commonly used typefaces in one country may not be used in others.']),('ch24.html',['Character images shown in the code charts are not prescriptive.','The representative glyph for each IRG source is not necessarily the only preferred glyph for the corresponding region','refer to regional standards or typographical conventions'])]:
  t=html(src/f)
  for v in vals:assert v in t;anchors.append(dict(file=f,body_sha256=hs(t.encode()),anchor_sha256=hs(v.encode())))
 rows={}
 for c,(i,n,order,serial,cp) in SAMPLE.items():
  text=raw(gf,i)
  pat=r'(?m)^'+re.escape(c)+r'\r?\n'+str(n)+r' 画\s+([1-5\s]+?)\r?\n'+serial+' '+cp+r'(?=\s|$)'
  m=list(re.finditer(pat,text));assert len(m)==1,(c,i)
  seq=''.join(m[0][1].split());assert seq==order and len(seq)==n and ord(c)==int(cp,16)
  rows[c]=dict(character=c,codepoint='U+'+format(ord(c),'04X'),count=n,stroke_classes=list(map(int,seq)),list_serial=serial,page_index=i,row_text_sha256=hs(m[0][0].encode()),norm='GF 0023—2020',scope='CN_STANDARD_TABLE_SAMPLE')
 # Explicit selected list-manual observations, not bulk extraction or approved rights.
 list_obs=[dict(page_index=4,printed=7,predicates=['total8105','tiers3500_3000_1605','tier1_basic_education_and_culture','tier1_2_general_publication_dictionary_information_processing','tier3_specialized_domains']),dict(page_index=6,printed=9,predicates=['section8_glyph_basis_modern_general_character_list','section8_order_GB13000_1_stroke_order','section9_variant_comparison_and_stroke_index_appendices','section10_possible_updates'])]
 license=(src/'noto-license.txt').read_text();assert 'SIL Open Font License' in license and 'Version 1.1.' in license
 chars='骨直令返具曜清木';fonts={};rasters={}
 for role,f in [('SC','sc.otf'),('JP','jp.otf')]:
  font=TTFont(src/f);cm=font.getBestCmap();assert all(ord(c) in cm for c in chars)
  for size in (64,80):
   pil=ImageFont.truetype(str(src/f),size);assert pil.getname()==('Noto Sans CJK '+role,'Regular')
   for c in chars:
    im=Image.new('L',(128,128));d=ImageDraw.Draw(im);d.text((8,8),c,font=pil,fill=255)
    assert im.getbbox() is not None and im.getbbox()[2]<128 and im.getbbox()[3]<128
    rasters[(c,role,size)]=dict(char=c,codepoint='U+'+format(ord(c),'04X'),font=role,font_sha256=PINS[f],glyph_id=cm[ord(c)],size=size,pixel_sha256=hs(im.tobytes()),bbox=list(im.getbbox()),raster='L_128x128_at_8_8')
  fonts[role]=dict(file=f,sha256=PINS[f],name=list(pil.getname()),cmap={c:cm[ord(c)] for c in chars})
  font.close()
 def ref(x):
  if not select(x,['char','norm','region','purpose']) or type(x['char'])is not str or x['char'] not in rows or x['norm']!='GF 0023—2020' or x['region']!='CN' or x['purpose'] not in ('TEACHING_REFERENCE','INFORMATION_PROCESSING'):return 'HOLD'
  return dict(row=rows[x['char']],glyph_conformance='NOT_ASSESSED',learner_performance='NOT_OBSERVED')
 def serial(x):
  if type(x)is not str or re.fullmatch(r'[0-9]{4}',x) is None:return 'HOLD'
  return [c for c,r in rows.items() if r['list_serial']==x]
 def by_seq(x):
  if type(x)is not list or any(type(i)is not int or not 1<=i<=5 for i in x) or not x:return 'HOLD'
  return sorted(c for c,r in rows.items() if r['stroke_classes']==x)
 def validate(x):
  if not select(x,['char','reference_pin','sequence']) or type(x['char'])is not str or x['char'] not in rows:return 'HOLD'
  r=rows[x['char']];v=x['sequence']
  if x['reference_pin']!=dig(r) or type(v)is not list or any(type(i)is not int or not 1<=i<=5 for i in v):return 'HOLD'
  return dict(class_sequence_equal=v==r['stroke_classes'],valid_prefix=v==r['stroke_classes'][:len(v)],length_matches=len(v)==r['count'],actual_stroke_direction='NOT_MEASURED',glyph_quality='UNKNOWN')
 def observe(x):
  if not select(x,['char','reference_pin','sequence','actor','hint','task_version']) or x['actor']!='SYNTHETIC' or type(x['hint'])is not bool or x['task_version']!='GF-CLASS-FIXTURE-1':return 'HOLD'
  if type(x['char'])is not str or x['char'] not in rows or x['reference_pin']!=dig(rows[x['char']]):return 'HOLD'
  if x['sequence'] is None:return dict(score=None,category='MISSING',glyph_quality='UNKNOWN',actual_writing='NOT_PERFORMED')
  v=validate({k:x[k] for k in ('char','reference_pin','sequence')})
  if type(v)is not dict:return 'HOLD'
  return dict(score=int(v['class_sequence_equal']),category='ASSISTED' if x['hint'] else 'SYNTHETIC_CLASS_SEQUENCE_ONLY',glyph_quality='UNKNOWN',actual_writing='NOT_PERFORMED')
 def obs_errors(xs):
  if type(xs)is not list:return 'HOLD'
  vs=[observe(x) for x in xs]
  if any(type(v)is not dict for v in vs):return 'HOLD'
  return dict(errors=[i for i,v in enumerate(vs) if v['score']==0],missing=[i for i,v in enumerate(vs) if v['score'] is None],mastery='NOT_INFERRED')
 def glyph(x):
  if not select(x,['char','font','size']) or type(x['char'])is not str or type(x['font'])is not str or type(x['size'])is not int:return 'HOLD'
  return rasters.get((x['char'],x['font'],x['size']),'HOLD')
 def reverse_pixel(x):
  if type(x)is not str or re.fullmatch('[0-9a-f]{64}',x) is None:return 'HOLD'
  return sorted([list(k) for k,v in rasters.items() if v['pixel_sha256']==x])
 def compare(x):
  if not select(x,['a','b']):return 'HOLD'
  a,b=glyph(x['a']),glyph(x['b'])
  if type(a)is not dict or type(b)is not dict:return 'HOLD'
  return dict(same_codepoint=a['codepoint']==b['codepoint'],same_pixels=a['pixel_sha256']==b['pixel_sha256'],font_changed=a['font_sha256']!=b['font_sha256'],size_changed=a['size']!=b['size'],glyph_conformance='NOT_ASSESSED',human_discrimination='NOT_MEASURED')
 cases=[]
 def check(q,v,fn,x,y):
  a=fn(x);assert canon(a)==canon(y),(q,v,a,y)
  cases.append(dict(id='H02.'+q+'.RQ01.'+v,rq='H02.'+q+'.RQ01',view=v,input=x,input_sha256=dig(x),actual=a,author_expected=y,passed=True))
 def g(c,f='SC',s=80):return dict(char=c,font=f,size=s)
 def cmp(a,b):return dict(a=a,b=b)
 def ce(cp,pixels,font,size):return dict(same_codepoint=cp,same_pixels=pixels,font_changed=font,size_changed=size,glyph_conformance='NOT_ASSESSED',human_discrimination='NOT_MEASURED')
 def n(c,**kw):return dict(dict(char=c,norm='GF 0023—2020',region='CN',purpose='TEACHING_REFERENCE'),**kw)
 def rr(c):return dict(row=rows[c],glyph_conformance='NOT_ASSESSED',learner_performance='NOT_OBSERVED')
 def v(c,seq):return dict(char=c,reference_pin=dig(rows[c]),sequence=seq)
 def ve(eq,prefix,length):return dict(class_sequence_equal=eq,valid_prefix=prefix,length_matches=length,actual_stroke_direction='NOT_MEASURED',glyph_quality='UNKNOWN')
 def o(c,seq,h=False):return dict(v(c,seq),actor='SYNTHETIC',hint=h,task_version='GF-CLASS-FIXTURE-1')
 def oe(score,cat):return dict(score=score,category=cat,glyph_quality='UNKNOWN',actual_writing='NOT_PERFORMED')
 # Actual pinned known SC/JP raster equality witnesses.
 for c in chars:
  assert (rasters[(c,'SC',80)]['pixel_sha256']==rasters[(c,'JP',80)]['pixel_sha256'])==(c=='木')
 q='01.04';check(q,'FORWARD',glyph,g('骨'),rasters[('骨','SC',80)])
 check(q,'REVERSE',reverse_pixel,rasters[('骨','SC',80)]['pixel_sha256'],[['骨','SC',80]])
 check(q,'INTERVENTION',compare,cmp(g('骨'),g('骨','JP')),ce(True,False,True,False))
 check(q,'COUNTEREXAMPLE',compare,cmp(g('木'),g('木','JP')),ce(True,True,True,False))
 check(q,'UNKNOWN_FONT',glyph,g('骨','OTHER'),'HOLD')
 q='05.03';check(q,'FORWARD',ref,n('木'),rr('木'))
 check(q,'REVERSE',serial,'0087',['木'])
 check(q,'INTERVENTION',ref,n('木',region='JP'),'HOLD')
 check(q,'COUNTEREXAMPLE',ref,n('骨'),'HOLD')
 for i,x in enumerate([n('木',norm='GF 0025—2021'),n('木',purpose='CERTIFY_GLYPH'),n('木',purpose='INFORMATION_PROCESSING')]):check(q,'BOUNDARY_'+str(i),ref,x,rr('木') if i==2 else 'HOLD')
 q='02.02';check(q,'FORWARD',ref,n('水'),rr('水'))
 check(q,'REVERSE',by_seq,[1,2,3,4],['木'])
 check(q,'INTERVENTION',validate,v('木',[1,3,2,4]),ve(False,False,True))
 check(q,'COUNTEREXAMPLE',validate,v('木',[1,2]),ve(False,True,False))
 check(q,'EXACT',validate,v('木',[1,2,3,4]),ve(True,True,True))
 check(q,'BAD_PIN',validate,dict(v('木',[1,2,3,4]),reference_pin=dig(rows['水'])),'HOLD')
 for i,s in enumerate([[True,2,3,4],[0,2,3,4],None,[1,2,3,4,5]]):check(q,'DENY_'+str(i),validate,v('木',s),'HOLD' if i<3 else ve(False,False,False))
 q='05.02';ok=o('木',[1,2,3,4]);bad=o('木',[1,3,2,4]);miss=o('木',None)
 check(q,'FORWARD',observe,ok,oe(1,'SYNTHETIC_CLASS_SEQUENCE_ONLY'))
 check(q,'REVERSE',obs_errors,[ok,bad,miss],dict(errors=[1],missing=[2],mastery='NOT_INFERRED'))
 check(q,'INTERVENTION',observe,dict(ok,hint=True),oe(1,'ASSISTED'))
 check(q,'COUNTEREXAMPLE',observe,miss,oe(None,'MISSING'))
 for i,x in enumerate([bad,dict(ok,actor='AI'),dict(ok,hint=1),dict(ok,task_version='OTHER'),dict(ok,reference_pin='BAD')]):check(q,'BOUNDARY_'+str(i),observe,x,oe(0,'SYNTHETIC_CLASS_SEQUENCE_ONLY') if i==0 else 'HOLD')
 q='05.04';check(q,'FORWARD',compare,cmp(g('直'),g('直','JP')),ce(True,False,True,False))
 check(q,'REVERSE',reverse_pixel,rasters[('木','SC',80)]['pixel_sha256'],[['木','JP',80],['木','SC',80]])
 check(q,'INTERVENTION',compare,cmp(g('直'),g('直','SC',64)),ce(True,False,False,True))
 check(q,'COUNTEREXAMPLE',compare,cmp(g('木'),g('木','JP')),ce(True,True,True,False))
 check(q,'UNKNOWN_HANDWRITING',glyph,g('骨','HANDWRITING'),'HOLD')
 q='04.01';check(q,'FORWARD',compare,cmp(g('木'),g('清')),ce(False,False,False,False))
 check(q,'REVERSE',reverse_pixel,rasters[('清','SC',80)]['pixel_sha256'],[['清','SC',80]])
 check(q,'INTERVENTION',compare,cmp(g('木'),g('清','JP')),ce(False,False,True,False))
 check(q,'COUNTEREXAMPLE',compare,cmp(g('清'),g('清','JP')),ce(True,False,True,False))
 check(q,'SELF',compare,cmp(g('木'),g('木')),ce(True,True,False,False))
 assert len({c['id'] for c in cases})==len(cases)
 sources=[dict(id='GF0023',url='https://hudong.moe.gov.cn/jyb_xwfb/moe_2082/siju/yywzxxgls/ztzl_yywzgfbz/202103/W020210318300204215237.pdf',files={f:PINS[f] for f in ['gf0023.pdf','gfpage.html']},rights='HOLD_CONSULT_ONLY',pages=581),dict(id='CN2013_LIST',url='https://www.moe.gov.cn/publicfiles/business/htmlfiles/moe/cmsmedia/other/2013/7/other98742.zip',files={f:PINS[f] for f in ['list.html','list.zip','list.pdf']},rights='HOLD',pages=137),dict(id='U17_CH18',url='https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-18/',sha256=PINS['ch18.html'],rights='HOLD'),dict(id='U17_CH24',url='https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-24/',sha256=PINS['ch24.html'],rights='HOLD'),dict(id='NOTO_CJK',url='https://github.com/notofonts/noto-cjk/tree/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans',files={f:PINS[f] for f in ['sc.otf','jp.otf','noto-license.txt']},rights='OFL1.1_DECLARATION_RELEASE_HOLD')]
 save(H/'results.json',dict(sources=sources,pages=pages,anchors=anchors,list_manual_observations=list_obs,official_rows=rows,font_metadata=fonts,rasters=[rasters[k] for k in sorted(rasters)],cases=cases,engine=dict(pdfium='4.30.0',Pillow=PIL.__version__,FreeType=features.version('freetype2'),fontTools=fontTools.__version__),scope='FINITE_SOURCE_AND_RENDER_EVIDENCE_NO_HUMAN_WRITING_NO_APPROVAL',full_rq_added=0))
 print('OFFICIAL_ROWS',len(rows),'PAGE_PINS',len(pages),'ANCHORS',len(anchors),'RASTERS',len(rasters),'CASES',len(cases))
if __name__=='__main__':main()
