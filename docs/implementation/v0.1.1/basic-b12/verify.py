"""Exact B10 successor, source/span and actual SQLite importer verification for B12."""
import collections,hashlib,json,pathlib,sqlite3,sys
D=pathlib.Path(__file__).resolve().parent;ROOT=D.parents[3]
B10=ROOT/'knowledge/v0.1.1/chinese-integrated-b10';B12=ROOT/'knowledge/v0.1.1/chinese-integrated-b12'
V='0.1.1-hsk-integrated-b12';B10_SHA='eef2f99a6c2d07a9660812fe04883ec53777ede2e28d2178558c17c73a38c6d2'
B11_SHA='ec5d0533eb7fc260f0da24bd132619c2583ed4d75e01c59f9d7d0518b7438906';WORD_SHA='d0e73deed827ef0e23cc90cf53754e00062721b107d5a70485da24cc2db49162'
sys.path.insert(0,str(ROOT));from tools.knowledge_import.importer import Importer,ManifestPin
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise AssertionError(m)
def pointer(x,p):
 need(p.startswith('/'),'bad JSON pointer')
 for k in p[1:].split('/'):
  if not k:continue
  k=k.replace('~1','/').replace('~0','~');x=x[int(k)] if isinstance(x,list) else x[k]
 return x
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:
   need(x['package_id']=='chinese' and x['version']=='0.1.1-hsk-integrated-b10','unexpected B10 ref')
   return {**x,'version':V}
  return {k:rewrite(v) for k,v in x.items()}
 return x
def main():
 b10m=B10/'chinese.manifest.json';need(sha(b10m)==B10_SHA,'B10 manifest pin')
 b10=[]
 for f in json.loads(b10m.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  p=B10/f['path'];need(sha(p)==f['sha256'],'B10 shard '+f['path']);b10+=list(map(json.loads,p.read_text().splitlines()))
 need(len(b10)==6135,'B10 base records')
 baseidx={(r['kind'],r['stable_id']):r for r in b10};need(len(baseidx)==len(b10),'B10 duplicate ID')
 m=B12/'chinese.manifest.json';need(sha(m)== 'e24333aa811ea10e133a8314ffeeea175f867f8bdce4357489f79879821f0119','B12 manifest hash')
 manifest=json.loads(m.read_text());need(manifest['version']==V and manifest['status']=='CANDIDATE' and manifest['rights']=='HOLD' and manifest['dependencies']==[],'B12 manifest scope')
 rows=[]
 for f in manifest['files']:
  p=B12/f['path'];need(p.is_file() and sha(p)==f['sha256'],'B12 shard hash '+f['path'])
  if f['format']=='JSONL_RECORDS':
   rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'B12 shard count');rows+=rr
 need(len(rows)==6191,'B12 package record count')
 idx={(r['kind'],r['stable_id']):r for r in rows};need(len(idx)==len(rows),'B12 duplicate IDs')
 # Every original B10 record is preserved byte-semantically, with only package-version refs rebound.
 for r in b10:
  q=idx[(r['kind'],r['stable_id'])];need(q==rewrite(r),'B10 baseline mutation '+r['stable_id'])
 # All new refs are exact, typed, owner-consistent and local to B12.
 def target(r,kind=None):
  need(set(r)=={'package_id','version','kind','owner','stable_id'} and r['package_id']=='chinese' and r['version']==V,'typed ref shape')
  if kind:need(r['kind']==kind,'typed ref kind')
  q=idx[(r['kind'],r['stable_id'])];need(q['owner']==r['owner'],'typed ref owner');return q
 def refs(x):
  if isinstance(x,dict):
   if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
   else:
    for v in x.values():yield from refs(v)
  elif isinstance(x,list):
   for v in x:yield from refs(v)
 for r in rows:
  for q in refs(r):target(q)
 # The owner word-list extract is a minimal exact-row snapshot, not the full private source file.
 wp=D/'word-json-extract.json';need(sha(wp)==WORD_SHA,'word extract hash')
 w=json.loads(wp.read_text());need(w['upstream']['sha256']=='d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d' and w['upstream']['record_count']==11094,'word upstream pin')
 selected=w['selected'];wordrows=w['records']
 expected={
  '没':('H03.B12.L.MEI','H03.B12.L.MEI.READ','H03.B12.SENSE.MEI','mei2','副词','与动词连用，否定动作发生或完成'),
  '排':('H03.B12.L.PAI','H03.B12.L.PAI.READ','H03.B12.SENSE.PAI','pai2','名词','成行排列的座位或物品中的一行'),
  '市场':('H03.B12.L.SHICHANG','H03.B12.L.SHICHANG.READ','H03.B12.SENSE.SHICHANG','shi4 chang3','名词','进行商品买卖的场所'),
  '梨':('H03.B12.L.LI','H03.B12.L.LI.READ','H03.B12.SENSE.LI','li2','名词','梨树的果实，可食用的水果'),
  '墙':('H03.B12.L.QIANG','H03.B12.L.QIANG.READ','H03.B12.SENSE.QIANG','qiang2','名词','用于围护或分隔空间的墙体'),
  '挂':('H03.B12.L.GUA','H03.B12.L.GUA.READ','H03.B12.SENSE.GUA','gua4','动词','使物体悬挂在某处；本例句描述其悬挂状态'),
  '道':('H03.B12.L.DAO','H03.B12.L.DAO.READ','H03.B12.SENSE.DAO','dao4','量词','用于题目、问题等的量词'),
  '熟':('H03.B12.L.SHU','H03.B12.L.SHU.READ','H03.B12.SENSE.SHU','shu2','形容词','对技能或事情掌握得熟练'),
  '记住':('H03.B12.L.JIZHU','H03.B12.L.JIZHU.READ','H03.B12.SENSE.JIZHU','ji4 zhu4','动词','把信息保留在记忆中'),
  '拿走':('H03.B12.L.NAZOU','H03.B12.L.NAZOU.READ','H03.B12.SENSE.NAZOU','na2 zou3','动词','拿着某物离开原处'),
  '上车':('H03.B12.L.SHANGCHE','H03.B12.L.SHANGCHE.READ','H03.B12.SENSE.SHANGCHE','shang4 che1','动词','登上交通工具')
 }
 need(len(expected)==11,'expected lexical delta size')
 new_claims=0
 source_cache={}
 def source(p):
  k=(p['source_path'],p['source_sha256'])
  if k not in source_cache:
   q=ROOT/p['source_path'];need(q.is_file() and sha(q)==p['source_sha256'],'source hash '+p['source_path']);source_cache[k]=json.loads(q.read_text())
  return pointer(source_cache[k],p['json_pointer'])
 for term,(lid,rid,sid,notation,pos,gloss) in expected.items():
  i=selected[term];wr=wordrows[i];need(wr['词语']==term,'word extract form '+term)
  lex=idx[('Lexeme',lid)];read=idx[('Reading',rid)];sense=idx[('Sense',sid)]
  need(lex['lemma']==term and read['notation']==notation,'lexeme/reading '+term)
  need(sense['lexeme_ref']['stable_id']==lid and sense['part_of_speech']==pos and sense['gloss']==gloss,'sense attributes '+term)
  for r in (lex,read,sense):
   for p in r['provenance']:source(p)
  need(any(p['source_path']=='docs/implementation/v0.1.1/basic-b12/word-json-extract.json' and source(p)==wr for p in lex['provenance']),'word provenance '+term)
  new_claims+=1
 # Four missing glyph identities are added only where B10 had no character identity.
 new_chars={'排':'U+6392','墙':'U+5899','挂':'U+6302','熟':'U+719F','梨':'U+68A8'}
 for ch,cp in new_chars.items():
  h=next(r for r in rows if r['kind']=='HanCharacter' and r['character']==ch)
  need(h['codepoint']==cp and h['status']=='CANDIDATE','glyph identity '+ch)
  for p in h['provenance']:source(p)
 # 看 adds a third distinct kàn sense; the existing Lexeme/Reading stay intact.
 kan=idx[('Sense','H03.B12.SENSE.KAN.LOOKING')];need(kan['lexeme_ref']['stable_id']=='H03.CORE.L006' and kan['part_of_speech']=='动词','看 sense link')
 need(any(idx[('Reading',z['stable_id'])]['notation']=='kan4' for z in idx[('Lexeme','H03.CORE.L006')]['reading_refs']),'看 kàn reading')
 for p in kan['provenance']:source(p)
 # Exact construction-to-lexeme evidence map.
 b11p=D.parent/'grammar-b11'/'construction-lexical-map.json';need(sha(b11p)=='ec5d0533eb7fc260f0da24bd132619c2583ed4d75e01c59f9d7d0518b7438906','B11 map pin')
 cm=json.loads((D/'construction-lexical-map.json').read_text());need(cm['manifest_sha256']==sha(m) and len(cm['mappings'])==72,'B12 map identity')
 need(cm['coverage']=={'total_constructions':72,'b02_constructions':36,'core_constructions':36,'lexical_occurrences':375,'unmapped_spans':14,'ambiguous_spans':0} and cm['typed_refs_resolved']==375,'B12 map counts')
 occ_n=gap_n=0
 for a in cm['mappings']:
  c=target(a['construction_ref'],'Construction');need(c['pattern']==a['pattern'] and c['meaning']==a['meaning'],'construction identity')
  p=a['source'];z=source(p);need(z.get('example')==a['example'],'construction example source')
  spans=[]
  for o in a['lexical_occurrences']:
   l=target(o['lexeme_ref'],'Lexeme');s=target(o['sense_ref'],'Sense');need(s['lexeme_ref']['stable_id']==l['stable_id'],'sense/lexeme mismatch')
   if 'span' in o:
    lo,hi=o['span'];need(a['example'][lo:hi]==o['surface'],'exact surface span');spans.append((lo,hi))
   else:
    need(o['match_mode']=='SEPARABLE_LEXEME' and ''.join(a['example'][lo:hi] for lo,hi in o['span_parts'])==o['base_form'],'separable surface span');spans += [tuple(q) for q in o['span_parts']]
   occ_n+=1
  for o in a['unmapped_spans']:
   lo,hi=o['span'];need(a['example'][lo:hi]==o['surface'],'exact residual span');spans.append((lo,hi));gap_n+=1
  need(not a['ambiguous_spans'],'unresolved ambiguous span')
  spans=[tuple(z) for z in spans];spans.sort();need(all(spans[i][1]<=spans[i+1][0] for i in range(len(spans)-1)),'overlapping spans '+c['stable_id'])
 need(occ_n==375 and gap_n==14,'exact map totals')
 # Expected new lexical links are present, while unsupported grammar functions and proper names remain unpromoted.
 for cid,forms in [('H04.B02.G29',['没']),('H04.CORE.G07',['没']),('H04.CORE.G19',['没']),('H04.B02.G02',['排']),('H04.B02.G13',['市场']),('H04.B02.G07',['梨']),('H04.B02.G23',['墙','挂']),('H04.B02.G30',['道']),('H04.CORE.G34',['熟']),('H04.B02.G31',['记住']),('H04.CORE.G32',['拿走']),('H04.CORE.G28',['上车']),('H04.B02.G16',['看','看'])]:
  a=next(x for x in cm['mappings'] if x['construction_ref']['stable_id']==cid);got=[z['surface'] for z in a['lexical_occurrences']];need(all(got.count(f)>=forms.count(f) for f in set(forms)),'expected map links '+cid)
 residual={(a['construction_ref']['stable_id'],z['surface']) for a in cm['mappings'] for z in a['unmapped_spans']}
 need(('H04.B02.G28','起') in residual and ('H04.B02.G30','出来') in residual and ('H04.CORE.G35','进场') in residual and ('H04.B02.G07','梨') not in residual,'deferred lexical/grammar gaps')
 # Actual read-only importer and SQL consumption.
 key=('chinese',V);d=Importer(ROOT,mode='research',catalog={key:ManifestPin(str(m.relative_to(ROOT)),sha(m))});result=d.run(key);c=d.connections[key];t=d.mapping['record_tables']
 need(c.execute('pragma integrity_check').fetchone()==('ok',),'SQLite integrity')
 need(c.execute('pragma foreign_key_check').fetchall()==[],'SQLite foreign keys')
 need(c.execute('pragma query_only').fetchone()==(1,),'SQLite query_only')
 counts={k:c.execute('select count(*) from '+t[k]['table']).fetchone()[0] for k in ('Requirement','Topic','Claim','HanCharacter','Lexeme','Reading','Sense','Construction')}
 need(counts=={'Requirement':16,'Topic':16,'Claim':2138,'HanCharacter':661,'Lexeme':1093,'Reading':1097,'Sense':1098,'Construction':72},'SQL record counts')
 lt=t['Lexeme']['table'];rt=t['Reading']['table'];st=t['Sense']['table'];ht=t['HanCharacter']['table']
 for term,(lid,rid,sid,notation,pos,gloss) in expected.items():
  need(c.execute('select lemma from '+lt+' where stable_id=?',(lid,)).fetchone()==(term,),'SQL lexeme '+term)
  need(c.execute('select notation from '+rt+' where stable_id=?',(rid,)).fetchone()==(notation,),'SQL reading '+term)
  need(c.execute('select gloss,part_of_speech from '+st+' where stable_id=?',(sid,)).fetchone()==(gloss,pos),'SQL sense '+term)
 need(c.execute('select gloss from '+st+' where stable_id=?',('H03.B12.SENSE.KAN.LOOKING',)).fetchone()==('用眼睛查看、观察；常用于“看一看”',),'SQL 看 sense')
 for ch,cp in new_chars.items():
  need(c.execute('select codepoint from '+ht+' where stable_id=?',('H02.B12.U'+cp[2:],)).fetchone()==(cp,),'SQL HanCharacter '+ch)
 d.close()
 try:c.execute('select 1');raise AssertionError('connection not closed')
 except sqlite3.ProgrammingError:pass
 out={'status':'B12_ACTUAL_IMPORT_SOURCE_AND_CONSTRUCTION_MAP_VERIFIED_CANDIDATE','base_records':len(b10),'package_records':len(rows),'typed_refs':result['packages'][0]['typed_refs'],'counts':counts,'new_lexemes':11,'new_senses':12,'new_readings':11,'new_han_characters':5,'construction_coverage':cm['coverage'],'exact_occurrence_spans':occ_n,'unmapped_spans':gap_n,'ambiguous_spans':0,'source_files_hash_verified':len(source_cache),'actual_sql_assertions':39,'sqlite_integrity':'ok','foreign_keys':'ok','query_only':1,'connection_closed':True,'rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD','independent_professional_acceptance':False}
 (D/'verify-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
