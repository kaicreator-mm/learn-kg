"""Prepare the exact two reference hearing trials; no human observations are generated."""
import base64,hashlib,json,secrets,html
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
A=R/'docs/implementation/g03-hsk-core-text-loop/audio-reference'
D=R/'docs/implementation/g03-hsk-core-delivery-preview/audio-witness-contract.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,msg):
 if not x:raise ValueError(msg)
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
need(sha(D.read_bytes())=='540fe694a674f953edf2abc7aff4c8382614d0e39beb999da4e48d979d0c0c5d','CONTRACT')
source=A/'sources.json';need(sha(source.read_bytes())=='b69915bcaba448c5df71c0d7c37a9084ceb29f9f2db2170780e6d0333f8a8197','SOURCE')
s=json.loads(source.read_bytes());rows=s['records'];need(len(rows)==2,'COUNT')
seal=H/'controller-unblind.json'
if seal.exists():
 m=json.loads(seal.read_text())
else:
 r=list(rows);secrets.SystemRandom().shuffle(r)
 m=dict(schema='HSK-HEARING-TRIAL-MAP-1',nonce=secrets.token_hex(32),trials=[dict(id='trial-'+secrets.token_hex(6),source_id=x['id'],source_label=x['declared_label'],media_sha256=x['sha256']) for x in r])
 save(seal,m)
commitment=sha(canon(m))
byid={x['id']:x for x in rows}
need(len(m['trials'])==2 and set(x['source_id'] for x in m['trials'])==set(byid),'BIJECTION')
need(len(set(x['id'] for x in m['trials']))==2,'IDS')
parts=[];public=[]
for i,t in enumerate(m['trials'],1):
 x=byid[t['source_id']];b=(A/x['file']).read_bytes()
 need(sha(b)==x['sha256']==t['media_sha256'] and len(b)==x['bytes'] and t['source_label']==x['declared_label'],'EXACT_BYTES')
 public.append(dict(id=t['id'],media_sha256=sha(b),bytes=len(b)))
 parts.append(f'''<section data-id="{html.escape(t['id'])}"><h2>片段 {i}</h2><audio controls preload="none" src="data:audio/ogg;base64,{base64.b64encode(b).decode()}"></audio><p>听辨结果（不能确定时填 UNKNOWN，不猜测）</p><label>听到的音节 <input name="syllable" placeholder="拼音或 UNKNOWN" required></label><label>感知声调 <select name="tone" required><option value="">请选择</option><option value="1">一声</option><option value="2">二声</option><option value="3">三声</option><option value="4">四声</option><option value="5">轻声</option><option value="UNKNOWN">UNKNOWN</option></select></label><label>感知词义 <select name="meaning" required><option value="">请选择</option><option value="买">买</option><option value="卖">卖</option><option value="UNKNOWN">UNKNOWN</option></select></label><label>把握程度 <select name="confidence" required><option value="">请选择</option><option value="HIGH">较高</option><option value="LOW">较低</option><option value="UNKNOWN">无法判断</option></select></label><label>备注（可选） <textarea name="notes"></textarea></label></section>''')
packet=dict(schema='HSK-HEARING-PACKET-1',status='PRESEALED_NOT_HEARD',commitment_sha256=commitment,trials=public,contract_sha256=sha(D.read_bytes()),source_manifest_sha256=sha(source.read_bytes()),attribution=s['attribution'],license=s['license'],license_url=s['license_url'])
save(H/'packet.json',packet)
# Opaque IDs and embedded exact audio; source labels and mapping not included in rendered HTML.
template='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>HSK 普通话独立听辨</title><style>body{font:16px/1.65 system-ui,sans-serif;max-width:720px;margin:24px auto;padding:0 18px;color:#202124}section{border:1px solid #ccc;border-radius:10px;padding:16px;margin:18px 0}label{display:block;margin:12px 0}input,select,textarea,button{font:inherit;padding:5px;max-width:100%}audio{width:100%}textarea{display:block;width:95%}small{color:#555}</style><h1>普通话独立听辨 · 两段录音</h1><p>用途：核验两段参考音频的感知音节、声调和词义，不评价个人水平。仅由实际能听辨普通话、且未见对应关系的独立听辨者填写。可以退出，不必提交。不要查看网页源代码、元数据或原文件名。</p><form id="f"><label>听辨者代号（不必填真实姓名） <input id="alias" required></label><label>设备/实际听辨方式 <input id="device" placeholder="例如耳机实际播放" required></label><label><input id="consent" type="checkbox" required> 自愿参与；结果只用于本次研究核验。</label><label><input id="blind" type="checkbox" required> 在填写前未查看片段对应关系，也未依据文件名或文字提示作答。</label>__SECTIONS__<label><input id="heard" type="checkbox" required> 我实际听过这两段声音；不能确定的内容已标为 UNKNOWN。</label><button type="submit">保存听辨结果 JSON</button><p id="msg" aria-live="polite"></p></form><hr><small>录音来源：Wei Gao, Vion Nicolas — The Shtooka Project, 29 October 2006。许可：<a href="https://creativecommons.org/licenses/by/2.0/fr/">CC BY 2.0 France</a>。原始字节未修改；具体来源对应关系在结果封存后揭示。</small><script>const packet=__PACKET__;const plays={};for(const s of document.querySelectorAll("section")){plays[s.dataset.id]=0;s.querySelector("audio").addEventListener("ended",()=>plays[s.dataset.id]++);}document.querySelector("#f").addEventListener("submit",e=>{e.preventDefault();const get=id=>document.getElementById(id);if(!Object.values(plays).every(n=>n>0)){get("msg").textContent="请先完整播放两段音频。若设备无法播放，不要提交听辨结果。";return;}const out={schema:"HSK-HEARING-OBS-1",commitment_sha256:packet.commitment_sha256,listener:get("alias").value.trim(),device:get("device").value.trim(),consent:get("consent").checked,blind_declaration:get("blind").checked,actual_hearing_declaration:get("heard").checked,recorded_at:new Date().toISOString(),trials:[...document.querySelectorAll("section")].map(s=>({id:s.dataset.id,media_sha256:packet.trials.find(t=>t.id===s.dataset.id).media_sha256,playback_ended_events:plays[s.dataset.id],...Object.fromEntries([...s.querySelectorAll("[name]")].map(x=>[x.name,x.value.trim()]))}))};if(!out.listener||!out.device||out.trials.some(t=>!t.syllable)){get("msg").textContent="请填写必要项目。";return;}const u=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)+"\\n"],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="hsk-hearing-observations.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);get("msg").textContent="已请求保存结果。请在查看答案前将该文件交给控制者。播放事件本身不是独立听辨证明。";});</script></html>'''
# Only packet metadata, not private mapping, in front-end.
(H/'hearing.html').write_text(template.replace('__SECTIONS__',''.join(parts)).replace('__PACKET__',canon(packet).decode()),encoding='utf-8')
print('sealed packet',commitment,'two exact originals embedded; HTML SHA256',sha((H/'hearing.html').read_bytes()))
