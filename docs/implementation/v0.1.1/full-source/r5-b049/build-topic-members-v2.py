"""Recover actual cross-page topic parent cells using local geometry and both adjacent pages."""
import pathlib,json,hashlib,re,collections,pymupdf
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
src=R/'syllabus.pdf';assert sha(src)=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
doc=pymupdf.open(src)
def extract(p):
 xs=[54,136,237,535];bounds=[[],[],[]];lines=collections.defaultdict(list)
 for x in p.get_drawings():
  q=x['rect']
  if q.height<1.2 and q.width>50:lines[round(q.y0,2)].append((q.x0,q.x1))
 for y,intervals in lines.items():
  merged=[]
  for a,z in sorted(intervals):
   if merged and a<=merged[-1][1]+1:merged[-1][1]=max(z,merged[-1][1])
   else:merged.append([a,z])
  for a,z in merged:
   if abs(z-535.8)<1.5:
    for j in range(3):
     if a<xs[j]+1:bounds[j].append(y)
 bounds=[sorted(set(b+[min(bounds[2]),max(bounds[2])])) for b in bounds]
 cells=[]
 for j,b in enumerate(bounds):
  cs=[]
  for a,z in zip(b,b[1:]):
   text=[]
   for q in p.get_text('dict')['blocks']:
    for l in q.get('lines',[]):
     if tuple(l['dir'])!=(1.,0.):continue
     x0,y0,x1,y1=l['bbox']
     if x0>=xs[j]-1 and x1<=xs[j+1]+1 and a<(y0+y1)/2<z:
      t=''.join(s['text'] for s in l['spans']).strip()
      if t and t not in ('汉考国际','际','汉'):text.append((y0,x0,t))
   cs.append((a,z,''.join(t for _,_,t in sorted(text))))
  cells.append(cs)
 rows=[]
 for a,z,t in cells[2]:
  if not t or t=='三级话题' or re.fullmatch(r'\d+个',t):continue
  y=(a+z)/2;parents=[next(c for c in cells[j] if c[0]<=y<=c[1]) for j in range(2)]
  rows.append({'text':t,'y':[a,z],'parents':parents})
 return rows
out={};audit=[];summary=[]
old=json.load(open(R/'r5-b048/topic-members.json'))
# Exact witnessed directional resolutions; an unlisted blank boundary fails closed.
rules={
 ('4',67,0,'HEAD'):('PREVIOUS','日常生活'),('4',67,1,'HEAD'):('PREVIOUS','家庭生活'),
 ('5',70,0,'HEAD'):('PREVIOUS','教育情况'),('5',71,0,'HEAD'):('PREVIOUS','当代社会'),
 ('6',72,0,'TAIL'):('NEXT','自然与环境'),('6',72,1,'TAIL'):('NEXT','自然'),
 ('6',74,0,'HEAD'):('PREVIOUS','当代社会'),
 ('7-9',75,0,'TAIL'):('NEXT','国家与社会'),
 ('7-9',76,1,'HEAD'):('PREVIOUS_HOLD','教育发展'),
 ('7-9',76,0,'TAIL'):('NEXT','文化与传统'),('7-9',76,1,'TAIL'):('NEXT','文学艺术'),
 ('7-9',78,0,'HEAD'):('PREVIOUS','自然与环境')}
used=set()
for lv,lo,hi,expected in [('4',66,68,77),('5',69,71,72),('6',72,74,68),('7-9',75,78,92)]:
 pages={n:extract(doc[n-1]) for n in range(lo,hi+1)};rows=[]
 for pn,rr in pages.items():
  for raw in rr:
   t=raw['text'];a,z=raw['y'];path=[];hold=False
   for j,(l,u,v) in enumerate(raw['parents']):
    if v:path.append(v);continue
    first=rr[0]['y'][0];last=rr[-1]['y'][1]
    boundary='HEAD' if l==first else 'TAIL' if u==last else 'INTERIOR'
    key=(lv,pn,j,boundary);assert key in rules,key
    direction,val=rules[key];used.add(key)
    adj=pn+1 if direction=='NEXT' else pn-1
    assert adj in pages
    witness=pages[adj][0 if direction=='NEXT' else -1]
    # For trailing new groups, require a new geometric cell after earlier source rows and actual next-page label.
    if direction=='NEXT':
     assert l>first and witness['parents'][j][2]==val,(key,witness)
    else:
     assert l==first
     # Earlier page may itself contain a verified forward-resolved blank; compare explicit witness or resolved preceding row.
     assert rows and (witness['parents'][j][2]==val or rows[-1]['path'][j]==val),(key,witness)
    hold|=direction=='PREVIOUS_HOLD'
    path.append(val);audit.append({'level_group':lv,'pdf_page':pn,'text':t,'parent_column':j+1,'empty_cell_y':[l,u],'boundary':boundary,'direction':direction,'adjacent_pdf_page':adj,'adjacent_source_label':witness['parents'][j][2],'resolved_label':val,'qualification':'HOLD' if direction=='PREVIOUS_HOLD' else 'SOURCE_PATH_CANDIDATE'})
   r={'id':f'R5.TOPIC.L{lv}.T{len(rows)+1:03d}','level_group':lv,'path':path+[t],'pdf_page':pn,'row_y':[a,z],'status':'SOURCE_TOPIC_PATH_CANDIDATE'}
   if hold:r.update(status='SOURCE_TOPIC_PATH_CANDIDATE_PARENT_BOUNDARY_HOLD',note='保留B048独立裁决HOLD：PDF76二级空白，教育发展跨页候选；即使一级邻页已修复，仍不晋升该条父级资格。')
   rows.append(r)
 assert len(rows)==expected
 assert len({r['path'][0] for r in rows})=={'4':7,'5':7,'6':7,'7-9':5}[lv]
 assert len({tuple(r['path'][:2]) for r in rows})=={'4':31,'5':29,'6':25,'7-9':29}[lv]
 for a,b in zip(rows,old['groups'][lv]):
  assert (a['id'],a['pdf_page'],a['row_y'],a['path'][-1])==(b['id'],b['pdf_page'],b['row_y'],b['path'][-1])
  if a!=b:summary.append({'id':a['id'],'old_path':b['path'],'new_path':a['path'],'old_status':b['status'],'new_status':a['status']})
 out[lv]=rows
assert used==set(rules)
by={r['id']:r for rows in out.values() for r in rows}
for i in ('R5.TOPIC.L6.T023','R5.TOPIC.L6.T024'):assert by[i]['path'][:2]==['自然与环境','自然']
assert by['R5.TOPIC.L7-9.T051']['path'][:2]==['文化与传统','文学艺术']
for n in range(21,26):assert by[f'R5.TOPIC.L7-9.T{n:03d}']['path'][0]=='国家与社会'
assert 'HOLD' in by['R5.TOPIC.L7-9.T026']['status']
assert len(summary)==9,(len(summary),summary)
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
data=dict(old,groups=out)
dump(H/'topic-members.json',data)
dump(H/'boundary-reconciliation.json',{'status':'PASS_BIDIRECTIONAL_PAGE_BOUNDARY_RECONCILIATION','source_sha256':sha(src),'checked_adjacent_page_pairs':[[66,67],[67,68],[69,70],[70,71],[72,73],[73,74],[75,76],[76,77],[77,78]],'visual_witness_scope':'Actual paired page crops reviewed in implementation; rules additionally require actual cell geometry and exact adjacent text.','counts':{'members':309,'empty_parent_cells_witnessed':len(audit),'distinct_empty_boundary_rules':len(used),'changed_parent_paths':8,'retained_hold':1,'unchanged_records':300},'empty_parent_witnesses':audit,'changes':summary,'new_topic_sha256':sha(H/'topic-members.json'),'old_topic_sha256':sha(R/'r5-b048/topic-members.json')})
print('PASS',len(audit),'blank-parent witnesses',len(summary),'changed records',sha(H/'topic-members.json'))
for x in summary:print(x)
