"""Independent exact-reference/source/span verifier for B11."""
import collections,hashlib,json,pathlib,sqlite3
D=pathlib.Path(__file__).resolve().parent;ROOT=D.parents[3];B10=ROOT/'knowledge/v0.1.1/chinese-integrated-b10';V='0.1.1-hsk-integrated-b10'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise AssertionError(m)
def pointer(x,p):
 for part in p[1:].split('/'):
  if not part:continue
  part=part.replace('~1','/').replace('~0','~');x=x[int(part)] if isinstance(x,list) else x[part]
 return x
def main():
 m=B10/'chinese.manifest.json';need(sha(m)=='eef2f99a6c2d07a9660812fe04883ec53777ede2e28d2178558c17c73a38c6d2','B10 manifest')
 rows=[]
 for f in json.loads(m.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  q=B10/f['path'];need(sha(q)==f['sha256'],'B10 shard '+f['path']);rows+=list(map(json.loads,q.read_text().splitlines()))
 idx={(r['kind'],r['stable_id']):r for r in rows};need(len(idx)==6135,'B10 records')
 src_cache={}
 def source(p):
  k=(p['source_path'],p['source_sha256'])
  if k not in src_cache:
   q=ROOT/p['source_path'];need(q.is_file() and sha(q)==p['source_sha256'],'source hash '+p['source_path']);src_cache[k]=json.loads(q.read_text())
  return pointer(src_cache[k],p['json_pointer'])
 def target(r,kind):
  need(set(r)=={'package_id','version','kind','owner','stable_id'},'typed ref shape')
  need(r['package_id']=='chinese' and r['version']==V and r['kind']==kind,'typed ref package/kind/version')
  x=idx[(kind,r['stable_id'])];need(x['owner']==r['owner'],'typed ref owner');return x
 x=json.loads((D/'construction-lexical-map.json').read_text());need(x['status']=='CANDIDATE_OWNER_RESEARCH_SIDECAR' and x['scope']=='HSK_ONLY','scope/status');need(x['manifest_sha256']==sha(m),'base manifest hash')
 maps=x['mappings'];need(len(maps)==72 and len({a['construction_ref']['stable_id'] for a in maps})==72,'72 unique constructions')
 need(sum(a['construction_ref']['stable_id'].startswith('H04.B02.') for a in maps)==36 and sum(a['construction_ref']['stable_id'].startswith('H04.CORE.') for a in maps)==36,'B02/core split')
 occ_n=gap_n=amb_n=0;all_spans=[]
 for a in maps:
  c=target(a['construction_ref'],'Construction');need(c['pattern']==a['pattern'] and c['meaning']==a['meaning'],'construction identity')
  p=a['source'];z=source(p);need(isinstance(z,dict) and z.get('example')==a['example'],'source example exact match')
  spans=[]
  for o in a['lexical_occurrences']:
   l=target(o['lexeme_ref'],'Lexeme');s=target(o['sense_ref'],'Sense');need(s['lexeme_ref']['stable_id']==l['stable_id'],'sense belongs to lexeme');need(l['lemma']==o.get('base_form',o['surface']) or o['match_mode']=='EXACT','lexeme lemma/surface');need(s['part_of_speech']==o['part_of_speech'] and s['gloss']==o['sense_gloss'],'sense attributes')
   if o['match_mode']=='SEPARABLE_LEXEME':
    need(l['lemma']=='睡觉' and ''.join(a['example'][b[0]:b[1]] for b in o['span_parts'])=='睡觉','separable lexical evidence')
    spans += o['span_parts']
   else:
    b=o['span'];need(a['example'][b[0]:b[1]]==o['surface'],'occurrence exact span');spans.append(b)
    if o['match_mode']=='BOUND_FORM':need(l['lemma']=='桌子' and a['example'][b[1]:b[1]+1]=='上','bound short form context')
   occ_n+=1
  for o in a['unmapped_spans']:
   b=o['span'];need(a['example'][b[0]:b[1]]==o['surface'],'unmapped exact span');spans.append(b);gap_n+=1
  for o in a['ambiguous_spans']:
   b=o['span'];need(a['example'][b[0]:b[1]]==o['surface'],'ambiguous exact span');need(len(o['candidates'])>1,'ambiguous must have alternatives')
   for q in o['candidates']:
    l=target(q['lexeme_ref'],'Lexeme');s=target(q['sense_ref'],'Sense');need(s['lexeme_ref']['stable_id']==l['stable_id'],'ambiguous sense belongs to lexeme')
   spans.append(b);amb_n+=1
  spans.sort();need(all(spans[i][1]<=spans[i+1][0] for i in range(len(spans)-1)),'overlapping spans '+c['stable_id'])
 need(occ_n==360 and gap_n==27 and amb_n==2,'expected B11 counts')
 need(len(src_cache)==2,'source files verified')
 unresolved=[(a['construction_ref']['stable_id'],q['surface']) for a in maps for q in a['ambiguous_spans']]
 need(unresolved==[('H04.B02.G16','看'),('H04.B02.G16','看')],'only ambiguous 看一看 occurrences remain')
 out={'status':'B11_EXACT_SOURCE_AND_REFERENCE_VERIFIED_CANDIDATE','base_records':len(rows),'constructions':len(maps),'b02_constructions':36,'core_constructions':36,'lexical_occurrences':occ_n,'unmapped_spans':gap_n,'ambiguous_spans':amb_n,'ambiguous_reason':'看一看 lacks an object; B10 does not yet support a safe distinction between reading and media-viewing senses','source_files_hash_verified':len(src_cache),'all_construction_source_pointers_verified':len(maps),'all_lexeme_and_sense_refs_resolved':occ_n+sum(len(a['candidates']) for z in maps for a in z['ambiguous_spans']),'all_surface_spans_exact':True,'overlapping_spans':0,'canonical_schema_changed':False,'official_hsk_membership':'UNKNOWN_HOLD','rights':'HOLD'}
 (D/'verify-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
