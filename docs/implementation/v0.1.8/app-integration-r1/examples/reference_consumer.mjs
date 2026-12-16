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
const plainText=(x,n=512)=>typeof x==='string'&&x.length>0&&x.length<=n&&!/[\x00-\x1f]/.test(x);
const integer=(x,lo=0,hi=2147483647)=>Number.isInteger(x)&&x>=lo&&x<=hi;
function ref(x){keys(x,'package_id version owner kind stable_id');check(Object.values(x).every(v=>plainText(v)),'typed reference')}
function sessionBinding(s){
 keys(s,'session_id generation version_binding');const v=s.version_binding;keys(v,'version predecessor view candidate_sha256 state_sha256');
 check(ident(s.session_id)&&integer(s.generation,1)&&v.version==='0.1.8'&&v.predecessor==='7f0ca97937d6d1a3b25131bd6af47a5a13772715'&&hash(v.state_sha256)&&((v.view==='ADOPTED'&&hash(v.candidate_sha256))||(v.view==='ROLLBACK'&&v.candidate_sha256===null)),'session binding');
}
function routeBinding(r){keys(r,'record_id goal role');ref(r.goal);check(ident(r.record_id)&&['SUPPORT','INDEPENDENT'].includes(r.role),'route')}
function presentationBinding(p){keys(p,'presentation_id route target');check(ident(p.presentation_id),'presentation id');routeBinding(p.route);const t=p.target;
 if(t.kind==='PRIOR_TASK'){keys(t,'kind task_ref');ref(t.task_ref)}
 else{keys(t,'kind case_ref asset_id asset_sha256');ref(t.case_ref);check(t.kind==='AUDIO'&&ident(t.asset_id)&&hash(t.asset_sha256),'target')}
}
function closure(c){keys(c,'connections_closed canonical_mutations persistent_sqlite');check(c.connections_closed===19&&c.canonical_mutations===0&&c.persistent_sqlite===false,'closure')}
function catalogRow(r){keys(r,'record_id level construct goal qualification availability route_status roles');ref(r.goal);
 check(ident(r.record_id)&&integer(r.level,1,9)&&['CHARACTER_FORM','STROKE_ORDER','LISTENING','PRONUNCIATION','PHONETIC_CONTRAST','READING','SPEAKING','CONTROLLED_WRITING','OPEN_WRITING'].includes(r.construct)&&ident(r.qualification)&&ident(r.availability)&&Array.isArray(r.roles)&&new Set(r.roles).size===r.roles.length&&r.roles.every(x=>['SUPPORT','INDEPENDENT'].includes(x))&&((r.route_status==='READY'&&r.roles.length>0)||(r.route_status==='HOLD'&&r.roles.length===0)),'catalog row')}
function observed(d){keys(d,'presentation result');presentationBinding(d.presentation);const r=d.result;
 check(r.independent_credit===false&&r.learner_effect==='NOT_TESTED'&&r.no_action===true,'result scope');
 if(d.presentation.target.kind==='PRIOR_TASK'){
  keys(r,'scope evaluation outcome observation_sha256 projection projection_sha256 decision reason decision_sha256 independent_credit no_action learner_effect');
  check(r.scope==='EXACT_PRIOR_ENGINEERING_SUPPORT'&&['evaluation','outcome','projection','decision','reason'].every(k=>ident(r[k]))&&['observation_sha256','projection_sha256','decision_sha256'].every(k=>hash(r[k])),'legacy result');
 }else{
  keys(r,'scope content independent_credit prior_route learner_effect feedback no_action');check(r.scope==='ENGINEERING_ONLY'&&r.prior_route==='HOLD'&&['REVIEW_ASKED_SLOTS','TRANSPORT_ONLY'].includes(r.feedback),'audio result');
  if(r.content!==null){keys(r.content,'outcome slots');const states=['CORRECT','INCORRECT','UNKNOWN'];check(states.includes(r.content.outcome)&&r.content.slots&&typeof r.content.slots==='object'&&!Array.isArray(r.content.slots)&&Object.entries(r.content.slots).length<=32&&Object.entries(r.content.slots).every(([k,v])=>plainText(k,128)&&states.includes(v)),'slot result')}
 }
}
function validateResponse(r){
 const d=r.data;
 switch(r.status){
 case 'CATALOG':keys(d,'rows');check(Array.isArray(d.rows)&&d.rows.length<=256,'catalog');d.rows.forEach(catalogRow);break;
 case 'OPENED':keys(d,Object.hasOwn(d,'previous_closure')?'session previous_closure':'session');sessionBinding(d.session);if(Object.hasOwn(d,'previous_closure'))closure(d.previous_closure);break;
 case 'DELIVERY':keys(d,'ticket display payload_b64');sessionBinding(d.ticket.session);presentationBinding(d.ticket.presentation);break;
 case 'PRESENTED':keys(d,'presentation delivery_id payload_sha256 exposure_count');presentationBinding(d.presentation);check(ident(d.delivery_id)&&hash(d.payload_sha256)&&integer(d.exposure_count),'presented');break;
 case 'OBSERVED':observed(d);break;
 case 'CLOSED':keys(d,'closure exposure_count');closure(d.closure);check(integer(d.exposure_count),'exposure');break;
 case 'PENDING':case 'ACK_ACCEPTED':case 'HOLD':case 'REJECTED':case 'STOP':case 'INTERRUPTED':check(d===null,'unexpected data');break;
 default:throw Error('unknown status');
 }
}
export function verifiedOffer(data,session,rid,route){
  keys(data,'ticket display payload_b64');const t=data.ticket;
  keys(t,'session request_id presentation delivery_id payload_sha256 payload_bytes encoding format');
  presentationBinding(t.presentation);sessionBinding(t.session);
  check(ident(t.delivery_id)&&ident(t.presentation.presentation_id)&&hash(t.payload_sha256)&&same(t.session,session)&&t.request_id===rid&&same(t.presentation.route,route),'ticket mismatch');
  check(Number.isInteger(t.payload_bytes)&&t.payload_bytes>0&&t.payload_bytes<=8388608,'payload length');
  check(typeof data.payload_b64==='string'&&data.payload_b64.length<=11184812,'base64 length');
  const b=Buffer.from(data.payload_b64,'base64');
  check(b.toString('base64')===data.payload_b64&&b.length===t.payload_bytes&&createHash('sha256').update(b).digest('hex')===t.payload_sha256,'payload mismatch');
  if(t.encoding==='UTF8_TEXT'){
    keys(data.display,'prompt response_slots modality');keys(t.presentation.target,'kind task_ref');
    check(t.format===null&&t.presentation.target.kind==='PRIOR_TASK'&&['TEXT','KEYBOARD'].includes(data.display.modality)&&Array.isArray(data.display.response_slots)&&data.display.response_slots.length>0&&data.display.response_slots.length<=32&&data.display.response_slots.every(x=>plainText(x,128)),'text format');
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
    validateResponse(r);return r;
  }
  async open(view='ADOPTED'){
    check(this.session===null,'close existing session first');const r=await this.call('OPEN',{view});check(r.status==='OPENED'&&r.data.session.version_binding.view===view,'open failed');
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
