"""Source-first task scope from actual owner syllabus. No learner achievement or textbook claim."""
import collections, hashlib, json, pathlib, re, zipfile, sys
import pymupdf
ROOT=pathlib.Path(__file__).resolve().parents[4]
HERE=pathlib.Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
raw=pathlib.Path(sys.argv[1]); assert sha(raw)=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
doc=pymupdf.open(raw);assert len(doc)==406
rows=[]
for lv,start,end in [('1',5,8),('2',9,13),('3',14,20),('4',21,31),('5',32,39),('6',40,47)]:
 tasks=[];task=None;item=None
 for page in range(start,end+1):
  ls=[(l['bbox'],''.join(s['text'] for s in l['spans']).strip()) for b in doc[page-1].get_text('dict')['blocks'] if 'lines' in b for l in b['lines'] if l['dir']==(1.,0.)]
  for (x,y,_,_),s in ls:
   if re.match(r'^[一二三四五六七八九十]+、',s):
    task=dict(level=lv,ordinal=len(tasks)+1,heading=s,pdf_page=page,items=[]);tasks.append(task);item=None
   elif s=='\uf0d8':
    assert task is not None
    item=dict(start_page=page,end_page=page,text='');task['items'].append(item)
   elif item is not None and 112<=x<125 and y<780:
    item['text']+=s;item['end_page']=page
 rows.extend(tasks)
with zipfile.ZipFile(ROOT/'b17-source.zip') as z:
 old=[v for v in map(json.loads,z.read('task-headings.jsonl').splitlines()) if v['level']!='7-9']
assert [{k:r[k] for k in ('level','ordinal','heading','pdf_page')} for r in rows]==old
assert len(rows)==136 and sum(len(r['items']) for r in rows)==589
assert all(r['items'] and all(i['text'] for i in r['items']) for r in rows)
doc.close()
p=ROOT/'knowledge/v0.1.1/chinese-integrated-b19j'
m=json.loads((p/'chinese.manifest.json').read_text())
assert sha(p/'chinese.manifest.json')=='9074388029fbe2bc011bc3f0b758c74b2c406d9827c8d9c9ca23c7ee484c2180'
prior={}
for f in m['files']:
 if f['format']!='JSONL_RECORDS':continue
 assert sha(p/f['path'])==f['sha256']
 for r in map(json.loads,(p/f['path']).read_text().splitlines()):
  if r['kind']!='SourceMembership' or not r['section'].startswith('HSK任务大纲'):continue
  fields={v['name']:v['value'] for v in r['raw_fields']}
  k=(fields['level'],r['ordinal']);assert k not in prior
  prior[k]=(r['stable_id'],re.sub(r'^[一二三四五六七八九十]+、','',fields['task_title']))
assert len(prior)==63
def modality(text):
 main=text.split('。',1)[0]
 if '听懂' in main:return 'LISTEN'
 if any(w in main for w in ['看懂','读懂','阅读','识别','辨认']):return 'READ'
 if re.search(r'写出|写文章|写短文|书写|填写|写下|写一|写作|撰写',main):return 'WRITE'
 if re.search(r'询问|问答|回答|口头|讲述|介绍|表达|交流|沟通|交谈|协商|说明|谈论|对话|咨询|描述',main):return 'SPEAK_CANDIDATE'
 return 'REVIEW'
counts=collections.defaultdict(collections.Counter)
for r in rows:
 k=(r['level'],r['ordinal']);title=r['heading'].split('、',1)[1]
 old=prior.get(k)
 if old:assert old[1]==title,(k,old,title)
 r['prior_membership_id']=old[0] if old else None
 r['registration_status']='EXISTING_TITLE_MATCH' if old else 'MISSING_TITLE'
 r['planned_member_id']=old[0] if old else f"H04.B19K.T{r['level']}.{r['ordinal']:02d}.MEMBER"
 r['textbook_mapping']='PENDING_ACTUAL_EDITION_AND_CHAPTER'
 counts[r['level']]['titles']+=1
 counts[r['level']]['prior_title_matches']+=int(bool(old))
 counts[r['level']]['descriptor_items']+=len(r['items'])
 for n,i in enumerate(r['items'],1):
  text=i.pop('text')
  i['ordinal']=n;i['candidate_modality']=modality(text);i['text_sha256']=hashlib.sha256(text.encode()).hexdigest()
  counts[r['level']][i['candidate_modality']]+=1
assert sum(v['prior_title_matches'] for v in counts.values())==63
assert all(i['candidate_modality']!='REVIEW' for r in rows for i in r['items'])
dump(HERE/'b19k-task-matrix.json',dict(scope='HSK1–6 full source task titles and ability bullet locators; candidate modality heuristic, not professional assessment; textbook mapping pending',source_sha256=sha(raw),baseline_manifest_sha256=sha(p/'chinese.manifest.json'),source_pages='PDF 5–47',parser_version=pymupdf.__version__,total_titles=136,prior_title_matches=63,missing_titles=73,descriptor_items=589,by_level={k:dict(v) for k,v in counts.items()},rows=rows))
print('TASK_MATRIX_VERIFIED',dict(counts))
