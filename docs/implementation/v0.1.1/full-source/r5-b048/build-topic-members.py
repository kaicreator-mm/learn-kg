"""Recover merged-cell topic paths from actual vector table rulings, not flattened reading order."""
import pathlib,json,hashlib,re,collections,bisect,pymupdf
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent
src=R/'syllabus.pdf';sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha(src)=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
doc=pymupdf.open(src);out={}
for lv,lo,hi,expected in [('4',66,68,77),('5',69,71,72),('6',72,74,68),('7-9',75,78,92)]:
 rows=[];carry=['','']
 for pn in range(lo,hi+1):
  p=doc[pn-1]
  bounds=[[],[],[]];xs=[54,136,237,535]
  lines=collections.defaultdict(list)
  for x in p.get_drawings():
   q=x['rect']
   if q.height<1.2 and q.width>50:lines[round(q.y0,2)].append((q.x0,q.x1))
  for y,intervals in lines.items():
   # A rule can be split at the column boundary (PDF68). Join touching segments.
   merged=[]
   for a,z in sorted(intervals):
    if merged and a<=merged[-1][1]+1:merged[-1][1]=max(z,merged[-1][1])
    else:merged.append([a,z])
   for a,z in merged:
    if abs(z-535.8)<1.5:
     for j in range(3):
      if a<xs[j]+1:bounds[j].append(y)
  bounds=[sorted(set(round(y,2) for y in b)) for b in bounds]
  bounds=[sorted(set(b+[bounds[2][0],bounds[2][-1]])) for b in bounds]
  assert all(len(b)>1 for b in bounds),(pn,bounds)
  cells=[]
  for j,b in enumerate(bounds):
   cs=[]
   for a,z in zip(b,b[1:]):
    text=[]
    for q in p.get_text('dict')['blocks']:
     for l in q.get('lines',[]):
      if tuple(l['dir'])!=(1.0,0.0):continue
      x0,y0,x1,y1=l['bbox']
      if x0>=xs[j]-1 and x1<=xs[j+1]+1 and a<(y0+y1)/2<z:
       t=''.join(s['text'] for s in l['spans']).strip()
       if t and t not in ('汉考国际','际','汉'):text.append((y0,x0,t))
    cs.append((a,z,''.join(t for _,_,t in sorted(text))))
   cells.append(cs)
  for a,z,t in cells[2]:
   if not t or t=='三级话题' or re.fullmatch(r'\d+个',t):continue
   y=(a+z)/2;path=[]
   for j in range(2):
    v=next((v for l,u,v in cells[j] if l<=y<=u),'')
    if v and v not in ('一级话题','二级话题') and not re.fullmatch(r'\d+个',v):carry[j]=v
    assert carry[j],(lv,pn,a,z,t,j)
    path.append(carry[j])
   rows.append({'id':f'R5.TOPIC.L{lv}.T{len(rows)+1:03d}','level_group':lv,'path':path+[t],'pdf_page':pn,'row_y':[a,z],'status':'SOURCE_TOPIC_PATH_CANDIDATE'})
 print(lv,len(rows),'first',rows[:1],'last',rows[-1:])
 assert len(rows)==expected,(lv,len(rows),expected)
 if lv!='7-9':assert len({tuple(r['path'][:2]) for r in rows})=={'4':31,'5':29,'6':25}[lv]
 else:
  assert len({r['path'][1] for r in rows})==29
  x=next(r for r in rows if r['path'][-1]=='教育高质量发展')
  assert x['pdf_page']==76 and x['path'][:2]==['国家与社会','教育发展']
  x['status']='SOURCE_TOPIC_PATH_CANDIDATE_PARENT_BOUNDARY_HOLD';x['note']='PDF76实见一级列国家与社会，二级列空白，教育发展承接自PDF75但上级变化；不强行确定跨页层级。'
 out[lv]=rows
(H/'topic-members.json').write_text(json.dumps({'source_sha256':sha(src),'groups':out,'counts':{k:len(v) for k,v in out.items()},'limits':['源表主题路径；不自动绑定义项、任务或先修，不宣称独立专业资格。']},ensure_ascii=False,indent=2)+'\n')
