"""Verify visually transcribed tracing-row glyphs against source text and exact graph identity."""
import collections, hashlib, json, pathlib, sys
import pymupdf
root=pathlib.Path(sys.argv[1]).resolve()
src=pathlib.Path(sys.argv[2]).resolve()
specpath=pathlib.Path(sys.argv[3]).resolve()
out=pathlib.Path(sys.argv[4]).resolve()
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
spec=json.loads(specpath.read_text())
assert sha(src)==spec['source']['sha256'] and src.stat().st_size==spec['source']['bytes']
base=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-l3sy01'
manifest=base/'chinese.manifest.json'
assert sha(manifest)==spec['parent_manifest_sha256']
m=json.loads(manifest.read_text())
hanfile=next(f for f in m['files'] if f['path']=='H02.jsonl')
assert sha(base/hanfile['path'])==hanfile['sha256']
bychar=collections.defaultdict(list)
for line in (base/hanfile['path']).open():
    x=json.loads(line)
    if x['kind']=='HanCharacter':
        bychar[x['character']].append(x)
normal={(v['page'],v['row']):v for v in spec['scope']['pinyin_normalizations']}
rows=[];prior=None;used=set()
with pymupdf.open(src) as doc:
    assert len(doc)==spec['source']['pages']
    for page in spec['pages']:
        n=page['pdf_page']; chars=page['glyph_sequence']; pg=doc[n-1]
        labels=sorted((w for w in pg.get_text('words') if w[0]<120),key=lambda w:w[1])
        assert len(labels)==len(chars), (n,len(labels),len(chars))
        assert set(page['continuation_rows'])<=set(range(1,len(chars)+1))
        for i,(ch,w) in enumerate(zip(chars,labels),1):
            assert abs(w[1]-(118.1+(i-1)*113.33))<1.0,(n,i,w)
            raw=w[4]; norm=normal.get((n,i))
            if norm:
                assert raw==norm['raw']; label=norm['value'];used.add((n,i))
            else:label=raw
            matches=bychar[ch]
            assert len(matches)<=1,(ch,len(matches))
            role='CONTINUATION' if i in page['continuation_rows'] else 'PRACTICE_START'
            if role=='CONTINUATION':
                assert prior and prior[2]==ch and prior[3]==label,(n,i,prior,ch,label)
            record=[n,i,ch,label,role,matches[0]['stable_id'] if matches else None]
            rows.append(record);prior=record
assert used==set(normal)
assert [p['pdf_page'] for p in spec['pages']]==list(range(spec['scope']['pages'][0],spec['scope']['pages'][1]+1))
counts={'pages':len(spec['pages']),'physical_rows':len(rows),'practice_starts':sum(r[4]=='PRACTICE_START' for r in rows),'continuation_rows':sum(r[4]=='CONTINUATION' for r in rows),'distinct_glyphs':len({r[2] for r in rows}),'linked_rows':sum(r[5] is not None for r in rows),'unlinked_rows':sum(r[5] is None for r in rows),'distinct_linked_glyphs':len({r[5] for r in rows if r[5]})}
result={'status':'SOURCE_ROW_INDEX_VERIFIED','source_sha256':sha(src),'source_spec_sha256':sha(specpath),'parent_manifest_sha256':sha(manifest),'graph_package':'chinese','graph_version':m['version'],'reference_kind':'HanCharacter','counts':counts,'columns':['pdf_page','physical_row','glyph','source_pinyin','row_role','han_character_id'],'rows':rows,'unlinked_glyphs':sorted({r[2] for r in rows if r[5] is None}),'boundary':spec['boundary']}
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'counts':counts,'unlinked_glyphs':result['unlinked_glyphs'],'index_sha256':sha(out)},ensure_ascii=False))
