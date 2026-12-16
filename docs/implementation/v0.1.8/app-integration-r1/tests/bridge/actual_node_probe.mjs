// Independent Node process using the actual AP03 Consumer and installed AP02 SDK.
import {readFileSync} from 'node:fs';
import {Consumer,Progress,verifiedOffer} from '../../examples/reference_consumer.mjs';
import {commandClient} from '../../bridge/command_client.mjs';
import assert from 'node:assert/strict';
const ready=JSON.parse(readFileSync(process.argv[2],'utf8'));
const progress=new Progress(process.argv[3]);
const c=new Consumer(commandClient(ready.endpoint,ready.headers),progress);
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function poll(rid,wanted){
 const end=Date.now()+20000;
 while(Date.now()<end){
  const r=await c.call('POLL',{session:c.session,target_request_id:rid});
  if(wanted.includes(r.status))return r;
  if(!['PENDING','DELIVERY'].includes(r.status))throw Error('unexpected terminal '+r.status);
  await sleep(15);
 }
 throw Error('poll timeout '+rid);
}
try{
 await c.open();
 const row=(await c.query({record_id:'MM02.LISTENING.L1'}))[0];
 assert.equal(row.route_status,'READY');
 const display=await c.present(row,'SUPPORT');
 assert.ok(display);
 assert.equal(c.buffer.length,177120);
 const result=await c.observe({synthetic:'unknown'});
 assert.equal(result.scope,'ENGINEERING_ONLY');
 assert.equal(result.independent_credit,false);
 assert.equal(progress.value.status,'OBSERVED');
 // Atomic reservation: two actual commands compete for one live prior worker.
 const route={record_id:row.record_id,goal:row.goal,role:'INDEPENDENT'};
 const starts=await Promise.all([c.call('PRESENT',{session:c.session,route}),c.call('PRESENT',{session:c.session,route})]);
 assert.deepEqual(starts.map(r=>r.status).sort(),['PENDING','REJECTED']);
 const rid=starts.find(r=>r.status==='PENDING').request_id;
 const delivered=await poll(rid,['DELIVERY']);
 const raw=Buffer.from(verifiedOffer(delivered.data,c.session,rid,route));
 assert.equal(raw.length,206400);
 const ticket=delivered.data.ticket;
 const bad=structuredClone(ticket);bad.payload_sha256='f'.repeat(64);
 assert.equal((await c.call('ACK',{session:c.session,ticket:bad})).status,'REJECTED');
 assert.equal((await c.call('ACK',{session:c.session,ticket})).status,'ACK_ACCEPTED');
 assert.equal((await c.call('ACK',{session:c.session,ticket})).status,'REJECTED');
 const p=await poll(rid,['PRESENTED']);
 assert.equal(p.data.exposure_count,2);
 const ob=await c.call('OBSERVE',{session:c.session,presentation:p.data.presentation,response:{synthetic:'unknown'}});
 assert.equal(ob.status,'OBSERVED');
 // Actual prior sink refusal, timeout and STOP: accepted exposures must stay at two.
 async function start(){
  const r=await c.call('PRESENT',{session:c.session,route});
  assert.equal(r.status,'PENDING');
  const d=await poll(r.request_id,['DELIVERY']);
  return {rid:r.request_id,ticket:d.data.ticket};
 }
 let pending=await start();
 assert.equal((await c.call('REFUSE',{session:c.session,ticket:pending.ticket})).status,'HOLD');
 assert.equal((await poll(pending.rid,['HOLD'])).status,'HOLD');
 assert.equal((await c.call('ACK',{session:c.session,ticket:pending.ticket})).status,'REJECTED');
 pending=await start();
 assert.equal((await poll(pending.rid,['HOLD'])).status,'HOLD');
 assert.equal((await c.call('ACK',{session:c.session,ticket:pending.ticket})).status,'REJECTED');
 pending=await start();
 assert.equal((await c.stop()).status,'STOP');
 assert.equal((await c.call('ACK',{session:c.session,ticket:pending.ticket})).status,'REJECTED');
 const closed=await c.close();
 assert.equal(closed.data.exposure_count,2);
 assert.equal(closed.data.closure.connections_closed,19);
 assert.equal(closed.data.closure.canonical_mutations,0);
 console.log(JSON.stringify({status:'ACTUAL_NODE_CONSUMER_PASS',bytes:[177120,206400],result_scope:result.scope,concurrent_reservation:'PASS',wrong_duplicate_ack:'REJECTED',refusal_timeout_stop:'PASS',exposure_count:closed.data.exposure_count,closure:closed.data.closure,progress:progress.value.status}));
}catch(e){
 if(c.session){try{await c.stop();await c.close()}catch{}}
 throw e;
}
