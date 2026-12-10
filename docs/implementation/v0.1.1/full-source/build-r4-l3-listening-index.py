"""Build source-grounded listening inventory; acoustic silence is not speech semantics."""
import hashlib,json,pathlib,re,subprocess,sys
import pymupdf
root,src,out=map(pathlib.Path,sys.argv[1:4])
here=root/'docs/implementation/v0.1.1/full-source'
graph=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-l3sy01'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_text())
def run(args):
    return subprocess.run(args,check=True,capture_output=True,text=True)
entry=read(here/'r4-04-course3-source-entry.json')
for k in ('workbook','answers'):
    assert sha(src/(k+'.pdf'))==entry['source_pins'][k]['sha256']
assert sha(graph/'chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
comp=next(x for x in map(json.loads,(graph/'H04.jsonl').open()) if x['stable_id']=='H04.B13.COMPETENCY.L3')
assert '听力理解' in comp['dimensions']
names='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth'.split()
items=[];assets=[]
with pymupdf.open(src/'answers.pdf') as ans,pymupdf.open(src/'workbook.pdf') as wb:
    assert len(ans)==19 and len(wb)==187
    for n in range(1,20):
        mock=n==19
        if mock:
            name='mock-test.mp3'; expected='92bcbede3d9c004c889247d56bd0af92e96391bbf4181392bdbccd4c4df4992c'; pages=[172,173,174,175]; total=30
        else:
            q=read(here/f'r4-owner-l3c{n:02d}-claims.json')['listening_check']
            assert q['count']==10 and q['answer_key_page']==n
            name=names[n-1]+'-lesson.mp3';pages=q['workbook_pages'];total=10
            expected=q.get('audio_sha256') if n!=12 else 'd97d449b8da32b588af48b183f5bffd7cec78577a2d0e8e3761a8ee1bd52d938'
        audio=src/name; digest=sha(audio); assert digest==expected,(n,digest,expected)
        info=json.loads(run(['ffprobe','-v','error','-show_entries','format=duration,size:stream=codec_name,sample_rate,channels','-of','json',str(audio)]).stdout)
        dur=float(info['format']['duration'])
        # Full-file decoding and a deterministic pause-candidate index in one pass.
        log=run(['ffmpeg','-nostdin','-hide_banner','-v','info','-xerror','-i',str(audio),'-af','silencedetect=noise=-35dB:d=0.7','-f','null','-']).stderr
        pauses=[]; start=None
        for line in log.splitlines():
            a=re.search(r'silence_start: ([\d.]+)',line)
            b=re.search(r'silence_end: ([\d.]+)',line)
            if a:start=float(a.group(1))
            if b and start is not None:
                end=float(b.group(1));assert 0<=start<=end<=dur+0.1
                pauses.append([round(start,3),round(end,3)]);start=None
        if start is not None:pauses.append([round(start,3),round(dur,3)])
        assert pauses and all(a[1]<=b[0] for a,b in zip(pauses,pauses[1:]))
        block=ans[n-1].get_text().split('一、听力',1)[1].split('二、阅读',1)[0]
        keys=[(int(i),v) for i,v in re.findall(r'^\s*(\d+)\s*[.．]\s*([A-F])\s*$',block,re.M)]
        assert [i for i,_ in keys]==list(range(1,total+1)),(n,keys)
        asset='MOCK' if mock else f'L3C{n:02d}'
        assets.append({'id':asset,'file':name,'sha256':digest,'bytes':audio.stat().st_size,'duration_seconds':dur,'streams':info['streams'],'decode':'PASS','pause_candidates_seconds':pauses,'pause_rule':'FFmpeg silencedetect -35 dB / 0.7 s; no question boundaries inferred','workbook_pdf_pages':pages,'answer_pdf_page':n})
        for i,key in keys:
            if mock:
                part=1 if i<=10 else 2 if i<=20 else 3
                page=172 if i<=5 else 173 if i<=10 else 174 if i<=20 else 175
            else:
                part=1 if i<=3 else 2 if i<=6 else 3
                page=pages[0] if part==1 else pages[1]
            assert 1<=page<=len(wb)
            items.append({'id':f'{asset}.Q{i:02d}','asset':asset,'question':i,'part':part,'workbook_pdf_page':page,'answer_pdf_page':n,'source_key':key,'competency_ref':comp['stable_id'],'dimension':'听力理解','semantic_status':'UNVERIFIED','audio_interval':None})
assert len(items)==210 and len({i['id'] for i in items})==210 and len(assets)==19
counts={'audio_assets':len(assets),'chapter_questions':180,'mock_questions':30,'question_keys':len(items),'full_decodes':len(assets),'pause_candidates':sum(len(a['pause_candidates_seconds']) for a in assets),'semantic_verified_questions':0,'question_time_alignment_verified':0}
result={'status':'SOURCE_AND_ACOUSTIC_INDEX_VERIFIED_SEMANTIC_PENDING','source_pins':{'workbook_sha256':sha(src/'workbook.pdf'),'answers_sha256':sha(src/'answers.pdf'),'parent_manifest_sha256':sha(graph/'chinese.manifest.json')},'counts':counts,'assets':assets,'items':items,'boundary':'Static keys are reference answers, not transcripts or learner responses. Pauses are acoustic candidates, not question boundaries or silence-free speech regions. No ASR or semantic inference performed; no canonical graph additions.'}
out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
print(json.dumps({'counts':counts,'index_sha256':sha(out)},ensure_ascii=False))
