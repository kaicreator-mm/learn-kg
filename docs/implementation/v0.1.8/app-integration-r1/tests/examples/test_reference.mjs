import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {Consumer,Progress,httpCommand} from '../../examples/reference_consumer.mjs';
const f=JSON.parse(readFileSync(process.argv[2],'utf8')),dir=mkdtempSync(join(tmpdir(),'lk-ap03-')),path=join(dir,'progress.json');
const env=(request_id,status,data=null)=>({request_id,status,reason:'OK',scope:'INTERNAL_RESEARCH_ENGINEERING_ONLY',learner_effect:'NOT_TESTED',independent_credit:false,data});
try{
 for(const mode of ['normal','corrupt','stale']){
  let offer,acks=0;
  const cmd=async q=>{
   if(q.op==='OPEN')return env(q.request_id,'OPENED',{session:f.session});
   if(q.op==='QUERY')return env(q.request_id,'CATALOG',{rows:[f.item]});
   if(q.op==='PRESENT'){offer=structuredClone(f.offer);offer.ticket.request_id=mode==='stale'?'wrong':q.request_id;if(mode==='corrupt')offer.payload_b64=Buffer.alloc(32,1).toString('base64');return env(q.request_id,'DELIVERY',offer)}
   if(q.op==='ACK'){assert.deepEqual(q.ticket,offer.ticket);assert.equal(client.buffer.length,32);acks++;return env(q.request_id,'ACK_ACCEPTED')}
   if(q.op==='POLL')return env(q.target_request_id,'PRESENTED',{presentation:offer.ticket.presentation,delivery_id:offer.ticket.delivery_id,payload_sha256:offer.ticket.payload_sha256,exposure_count:1});
   if(q.op==='OBSERVE')return env(q.request_id,'OBSERVED',{presentation:offer.ticket.presentation,result:f.result});
   throw Error(q.op)
  };
  const client=new Consumer(cmd,new Progress(path));await client.open();const item=(await client.query({level:1}))[0];
  if(mode==='normal'){assert.deepEqual(await client.present(item),f.offer.display);assert.equal(acks,1);assert.deepEqual(await client.observe({slot:'synthetic'}),f.result);assert(!readFileSync(path,'utf8').includes('synthetic'))}
  else{await assert.rejects(client.present(item));assert.equal(acks,0);assert.equal(client.presented,null)}
 }
 const p=new Progress(path);p.save('PENDING',f.session,f.item.record_id,'interrupted');assert.equal(new Progress(path).value.status,'INTERRUPTED');
 assert.throws(()=>httpCommand('http://example.com/'));
 console.log('NODE_FIXTURE_PASS normal corrupt stale restart nonloopback');
}finally{rmSync(dir,{recursive:true,force:true})}

const td=mkdtempSync(join(tmpdir(),'lk-ap03-text-')),tp=join(td,'progress.json');
try{
 for(const mode of ['normal','prompt_mismatch']){
  let offer,acks=0;
  const cmd=async q=>{
   if(q.op==='OPEN')return env(q.request_id,'OPENED',{session:f.session});
   if(q.op==='SWITCH')return env(q.request_id,'OPENED',{session:f.text.session,previous_closure:f.text.closure});
   if(q.op==='QUERY')return env(q.request_id,'CATALOG',{rows:[f.text.item]});
   if(q.op==='PRESENT'){offer=structuredClone(f.text.offer);offer.ticket.request_id=q.request_id;if(mode==='prompt_mismatch')offer.display.prompt='wrong';return env(q.request_id,'DELIVERY',offer)}
   if(q.op==='ACK'){assert.deepEqual(q.ticket,offer.ticket);assert.equal(client.buffer.toString('utf8'),f.text.offer.display.prompt);acks++;return env(q.request_id,'ACK_ACCEPTED')}
   if(q.op==='POLL')return env(q.target_request_id,'PRESENTED',{presentation:offer.ticket.presentation,delivery_id:offer.ticket.delivery_id,payload_sha256:offer.ticket.payload_sha256,exposure_count:1});
   if(q.op==='OBSERVE')return env(q.request_id,'OBSERVED',{presentation:offer.ticket.presentation,result:f.text.result});
   if(q.op==='CLOSE')return env(q.request_id,'CLOSED',{closure:f.text.closure,exposure_count:1});
   throw Error(q.op)
  };
  const client=new Consumer(cmd,new Progress(tp));await client.open();assert.deepEqual(await client.switch('ROLLBACK'),f.text.session);const item=(await client.query({level:3}))[0];
  if(mode==='normal'){assert.deepEqual(await client.present(item),f.text.offer.display);assert.equal(acks,1);assert.deepEqual(await client.observe({answer:'synthetic'}),f.text.result);assert.equal((await client.close()).status,'CLOSED')}
  else{await assert.rejects(client.present(item));assert.equal(acks,0)}
 }
 console.log('NODE_TEXT_SWITCH_FIXTURE_PASS normal prompt_mismatch close');
}finally{rmSync(td,{recursive:true,force:true})}
