"""Verify actual MP3 bytes, audio stream and full decoding; no transcription or listening qualification."""
import json,hashlib,pathlib,subprocess,concurrent.futures,re,sys,collections
P=pathlib.Path; inv,folder,out=map(P,sys.argv[1:])
src=json.loads(inv.read_text())
def verify(r):
 p=folder/r['Name']; m=re.fullmatch(r'(\d+)--?(\d+)\.mp3',p.name);assert m and p.stat().st_size==r['Size']
 a=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,sample_rate,channels:format=duration','-of','json',str(p)]))
 stream=[s for s in a['streams'] if s['codec_type']=='audio'];assert len(stream)==1 and stream[0]['codec_name']=='mp3'
 duration=float(a['format']['duration']);assert duration>0
 d=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(p),'-map','0:a:0','-f','null','-'],capture_output=True,timeout=20)
 return {'lesson':int(m[1]),'track':int(m[2]),'filename':p.name,'drive_file_id':r['ID'],'bytes':r['Size'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'duration_seconds':round(duration,3),'sample_rate':int(stream[0]['sample_rate']),'channels':stream[0]['channels'],'codec':'mp3','decode_status':'PASS' if d.returncode==0 else 'HOLD','decode_error':d.stderr.decode()[:1000] if d.returncode else None,'semantic_status':'NOT_LISTENED_OR_TRANSCRIBED'}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: rows=sorted(ex.map(verify,src),key=lambda r:(r['lesson'],r['track']))
keys={(r['lesson'],r['track']) for r in rows};assert len(keys)==len(rows)==77
missing=sorted({(l,t) for l in range(1,21) for t in range(1,9)}-keys)
d={'task':'R4-C4','status':'TECHNICAL_AUDIO_INVENTORY_NOT_SEMANTICALLY_QUALIFIED','drive_directory':'learn-kg/HSK3.0/HSK-4/HSK4 课文听力','expected_numbering_basis':'20 lessons x 8 track slots; provisional pattern, not a claim that all 160 tracks are published or required','counts':{'files':len(rows),'bytes':sum(r['bytes'] for r in rows),'decoded':sum(r['decode_status']=='PASS' for r in rows),'decode_holds':sum(r['decode_status']!='PASS' for r in rows),'missing_upper_slots':sum(l<=10 for l,t in missing),'missing_lower_slots':sum(l>10 for l,t in missing),'semantic_reviews':0,'duration_seconds':round(sum(r['duration_seconds'] for r in rows),3)},'missing_expected_slots':[{'lesson':l,'track':t,'status':'NOT_IN_CURRENT_DIRECTORY'} for l,t in missing],'records':rows,'methodology':'Normalize filename separators without merging bytes; pin Drive IDs, exact SHA256, duration and full CPU decode; distinguish source availability, technical decodability and spoken semantic alignment. No audio redistributed.'}
out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(d['counts']);print('SHA256',hashlib.sha256(out.read_bytes()).hexdigest())
