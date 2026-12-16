// AP03 reference client: configurable local command transport; no scoring.
import {createHash,randomUUID} from 'node:crypto';
import {readFileSync,writeFileSync,renameSync,mkdirSync,openSync,fsyncSync,closeSync} from 'node:fs';
import {dirname} from 'node:path';
import {TextDecoder} from 'node:util';
const check=(ok,reason)=>{if(!ok)throw Error(reason)};
const canonical=x=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x;
const same=(a,b)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
const keys=(x,k)=>check(x&&typeof x==='object'&&!Array.isArray(x)&&same(Object.keys(x).sort(),k.split(' ').sort()),'invalid fields');
const ident=x=>typeof x==='string'&&/^[A-Za-z0-9._:-]{1,128}$/.test(x);
const hash=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
const scope='INTERNAL_RESEARCH_ENGINEERING_ONLY';
export function verifiedOffer(data,session,rid,route){
  keys(data,'ticket display payload_b64');const t=data.ticket;
  keys(t,'session request_id presentation delivery_id payload_sha256 payload_bytes encoding format');
  keys(t.presentation,'presentation_id route target');
  check(ident(t.delivery_id)&&ident(t.presentation.presentation_id)&&hash(t.payload_sha256)&&same(t.session,session)&&t.request_id===rid&&same(t.presentation.route,route),'ticket mismatch');
  check(Number.isInteger(t.payload_bytes)&&t.payload_bytes>0&&t.payload_bytes<=8388608,'payload length');
  check(typeof data.payload_b64==='string'&&data.payload_b64.length<=11184812,'base64 length');
  const b=Buffer.from(data.payload_b64,'base64');
  check(b.toString('base64')===data.payload_b64&&b.length===t.payload_bytes&&createHash('sha256').update(b).digest('hex')===t.payload_sha256,'payload mismatch');
  if(t.encoding==='UTF8_TEXT'){
    keys(data.display,'prompt response_slots modality');keys(t.presentation.target,'kind task_ref');
    check(t.format===null&&t.presentation.target.kind==='PRIOR_TASK'&&['TEXT','KEYBOARD'].includes(data.display.modality)&&Array.isArray(data.display.response_slots)&&data.display.response_slots.length>0,'text format');
    check(new TextDecoder('utf-8',{fatal:true}).decode(b)===data.display.prompt,'prompt mismatch');
  }else{
    keys(data.display,'question');keys(t.presentation.target,'kind case_ref asset_id asset_sha256');keys(t.format,'sample_rate channels sample_bits frames');
    const f=t.format;
    check(t.encoding==='PCM_S16LE'&&t.presentation.target.kind==='AUDIO'&&hash(t.presentation.target.asset_sha256)&&ident(t.presentation.target.asset_id)&&typeof data.display.question==='string'&&data.display.question.length>0&&f.sample_bits===16&&Number.isInteger(f.frames)&&f.frames>0&&Number.isInteger(f.channels)&&f.channels>=1&&f.channels<=8&&Number.isInteger(f.sample_rate)&&f.sample_rate>=8000&&f.sample_rate<=192000&&f.frames*f.channels*2===b.length,'PCM format');
  }
  return b;
}
export class Progress{
  constructor(path){this.path=path;this.value=null;try{this.value=JSON.parse(readFileSync(path,'utf8'))}catch(e){if(e.code!=='ENOENT')throw e}
    if(this.value?.status==='PENDING')this.save('INTERRUPTED',this.value.session,this.value.record_id,this.value.request_id)}
  save(status,session,record_id,request_id){
    check(['PENDING','INTERRUPTED','HOLD','REJECTED','STOP','OBSERVED','CLOSED'].includes(status),'progress status');
    const v={status,session,record_id,request_id},tmp=this.path+'.'+randomUUID();
    mkdirSync(dirname(this.path),{recursive:true});
    const fd=openSync(tmp,'wx',0o600);try{writeFileSync(fd,JSON.stringify(v));fsyncSync(fd)}finally{closeSync(fd)}
    renameSync(tmp,this.path);this.value=v;
  }
}
export function httpCommand(endpoint,headers={}){
  const u=new URL(endpoint);check(u.protocol==='http:'&&['127.0.0.1','[::1]'].includes(u.hostname)&&!u.username&&!u.password,'loopback endpoint required');
  return async req=>{
    const response=await fetch(u,{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify(req),redirect:'error',signal:AbortSignal.timeout(20000)});
    const reader=response.body.getReader();let size=0,parts=[];
    try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;check(size<=12000000,'response too large');parts.push(value)}}finally{await reader.cancel()}
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(parts)));
  };
}
export class Consumer{
  constructor(command,progress,timeout=20000){this.command=command;this.progress=progress;this.timeout=timeout;this.session=null;this.buffer=null;this.presented=null}
  async call(op,data={},request_id=randomUUID()){
   const r=await this.command({op,request_id,...data});
    keys(r,'request_id status reason scope learner_effect independent_credit data');
    check(r.request_id===(op==='POLL'?data.target_request_id:request_id)&&r.scope===scope&&r.learner_effect==='NOT_TESTED'&&r.independent_credit===false&&ident(r.reason),'response correlation/scope');
    return r;
  }
  async open(view='ADOPTED'){
    const r=await this.call('OPEN',{view});check(r.status==='OPENED'&&r.data.session.version_binding.view===view,'open failed');
    this.session=r.data.session;this.buffer=null;this.presented=null;return this.session;
  }
  async query(query={}){const r=await this.call('QUERY',{query});check(r.status==='CATALOG'&&Array.isArray(r.data.rows),'query failed');return r.data.rows}
  async present(row,role='SUPPORT'){
    check(this.session&&row.route_status==='READY'&&row.roles.includes(role),'route held');
    this.buffer=null;this.presented=null;
    const route={record_id:row.record_id,goal:row.goal,role};
    const rid=randomUUID();this.progress.save('PENDING',this.session,row.record_id,rid);
    let r=await this.call('PRESENT',{session:this.session,route},rid);
    const deadline=performance.now()+this.timeout;let ticket=null,display=null;
    for(;;){
      if(r.status==='DELIVERY'){
        check(ticket===null,'duplicate delivery');
        this.buffer=Buffer.from(verifiedOffer(r.data,this.session,rid,route));
        ticket=structuredClone(r.data.ticket);display=structuredClone(r.data.display);
        const ack=await this.call('ACK',{session:this.session,ticket});check(ack.status==='ACK_ACCEPTED','ack rejected');
      }else if(r.status==='PRESENTED'){
        const d=r.data;check(ticket&&same(d.presentation,ticket.presentation)&&d.delivery_id===ticket.delivery_id&&d.payload_sha256===ticket.payload_sha256,'presentation correlation');
        this.presented=structuredClone(d.presentation);return display;
      }else if(['HOLD','REJECTED','STOP','INTERRUPTED'].includes(r.status)){
        this.progress.save(r.status,this.session,row.record_id,rid);this.buffer=null;return null;
      }else check(r.status==='PENDING','unexpected presentation status');
      if(performance.now()>=deadline){this.progress.save('INTERRUPTED',this.session,row.record_id,rid);this.buffer=null;throw Error('timeout; STOP before reopening')}
      await new Promise(resolve=>setTimeout(resolve,20));
      r=await this.call('POLL',{session:this.session,target_request_id:rid});
    }
  }
  async observe(response){
    check(this.presented,'no presentation');const p=this.presented;
    const r=await this.call('OBSERVE',{session:this.session,presentation:p,response});
    check(r.status==='OBSERVED'&&same(r.data.presentation,p)&&r.data.result.independent_credit===false&&r.data.result.learner_effect==='NOT_TESTED','observation correlation/scope');
    this.progress.save('OBSERVED',this.session,p.route.record_id,r.request_id);
    this.presented=null;this.buffer=null;return r.data.result;
  }
  async stop(){const r=await this.call('STOP',{session:this.session});check(r.status==='STOP','stop failed');this.progress.save('STOP',this.session,null,r.request_id);this.presented=null;this.buffer=null;return r}
  async switch(view){const previous=this.session,r=await this.call('SWITCH',{session:previous,view});check(r.status==='OPENED'&&r.data.previous_closure&&r.data.previous_closure.connections_closed===19&&r.data.previous_closure.canonical_mutations===0&&r.data.previous_closure.persistent_sqlite===false&&r.data.session.version_binding.view===view&&!same(r.data.session,previous),'switch failed');this.session=r.data.session;this.presented=null;this.buffer=null;this.progress.save('CLOSED',previous,null,r.request_id);return this.session}
  async close(){const r=await this.call('CLOSE',{session:this.session});check(r.status==='CLOSED','close failed');this.progress.save('CLOSED',this.session,null,r.request_id);this.session=null;this.presented=null;this.buffer=null;return r}
}
