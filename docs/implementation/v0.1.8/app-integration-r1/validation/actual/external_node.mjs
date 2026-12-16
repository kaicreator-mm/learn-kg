// AP04 reference Node consumer with actual installed Python SDK, independent process.
import {readFileSync} from 'node:fs';
import {Consumer, Progress, verifiedOffer} from '../../examples/reference_consumer.mjs';
import {commandClient} from '../../bridge/command_client.mjs';
import assert from 'node:assert/strict';
const ready=JSON.parse(readFileSync(process.argv[2],'utf8'));
const progress=new Progress(process.argv[3]);
const c=new Consumer(commandClient(ready.endpoint,ready.headers),progress);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const answers=d=>Object.fromEntries(d.response_slots.map(k=>[k,'UNKNOWN_SYNTHETIC']));
try{
 await c.open();
 const reading=(await c.query({record_id:'MM02.READING.L3'}))[0];
 const audio=(await c.query({record_id:'MM02.LISTENING.L1'}))[0];
 let display=await c.present(reading);
 assert.equal(c.buffer.toString('utf8'),display.prompt);
 let result=await c.observe(answers(display));
 assert.equal(result.projection,'PROJECTED');
 assert.equal(result.independent_credit,false);
 const legacy={scope:result.scope,outcome:result.outcome,projection:result.projection,decision:result.decision};
 display=await c.present(audio,'SUPPORT');
 assert.ok(display);
 assert.equal(c.buffer.length,177120);
 result=await c.observe({synthetic:'unknown'});
 assert.equal(result.scope,'ENGINEERING_ONLY');
 assert.equal(result.independent_credit,false);
 const accepted=structuredClone(progress.value);
 const unavailable=(await c.query({record_id:'MM02.LISTENING.L2'}))[0];
 assert.equal(unavailable.route_status,'HOLD');
 const hold=await c.call('PRESENT',{session:c.session,route:{record_id:unavailable.record_id,goal:unavailable.goal,role:'SUPPORT'}});
 assert.equal(hold.status,'HOLD');
 const route={record_id:audio.record_id,goal:audio.goal,role:'INDEPENDENT'};
 const start=await c.call('PRESENT',{session:c.session,route});
 assert.equal(start.status,'PENDING');
 let d;const end=Date.now()+20000;
 while(Date.now()<end){
  d=await c.call('POLL',{session:c.session,target_request_id:start.request_id});
  if(d.status==='DELIVERY')break;
  assert.equal(d.status,'PENDING');await sleep(10);
 }
 assert.equal(d.status,'DELIVERY');
 assert.equal(verifiedOffer(d.data,c.session,start.request_id,route).length,206400);
 const old=structuredClone(c.session);
 // Switch drains old worker and cancels unacknowledged audio.
 await c.switch('ROLLBACK');
 assert.notEqual(c.session.session_id,old.session_id);
 assert.equal((await c.call('ACK',{session:old,ticket:d.data.ticket})).status,'REJECTED');
 assert.equal((await c.query({record_id:audio.record_id}))[0].route_status,'HOLD');
 display=await c.present((await c.query({record_id:reading.record_id}))[0]);
 result=await c.observe(answers(display));
 assert.equal(result.projection,'PROJECTED');
 assert.equal(result.independent_credit,false);
 assert.equal(accepted.status,'OBSERVED');
 await c.stop();
 const final=await c.close();
 assert.equal(final.data.closure.connections_closed,19);
 assert.equal(final.data.exposure_count,1);
 const persisted=JSON.parse(readFileSync(process.argv[3],'utf8'));
 assert.deepEqual(Object.keys(persisted).sort(),['record_id','request_id','session','status']);
 console.log(JSON.stringify({status:'AP04_EXTERNAL_NODE_PASS',reading:legacy,audio_scope:'ENGINEERING_ONLY',
  audio_bytes:177120,unsupported:'HOLD',rollback_audio:'HOLD',stale_ack:'REJECTED',prior_observed:'PRESERVED_IN_RECEIPT',
  post_rollback_reading:result.projection,closure:final.data.closure,learner_effect:'NOT_TESTED'}));
}catch(e){
 if(c.session){try{await c.stop();await c.close()}catch{}}
 throw e;
}
