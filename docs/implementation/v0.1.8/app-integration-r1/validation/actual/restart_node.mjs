// Two real external Node invocations: exit with actual pending offer, then recover.
import {readFileSync} from 'node:fs';
import {Consumer,Progress,verifiedOffer} from '../../examples/reference_consumer.mjs';
import {commandClient} from '../../bridge/command_client.mjs';
import assert from 'node:assert/strict';
const [mode,readyFile,progressFile]=process.argv.slice(2);
const ready=JSON.parse(readFileSync(readyFile,'utf8'));
const progress=new Progress(progressFile);
const c=new Consumer(commandClient(ready.endpoint,ready.headers),progress);
if(mode==='interrupt'){
 await c.open();
 const row=(await c.query({record_id:'MM02.LISTENING.L1'}))[0];
 const route={record_id:row.record_id,goal:row.goal,role:'SUPPORT'};
 const request=await c.call('PRESENT',{session:c.session,route});
 assert.equal(request.status,'PENDING');
 progress.save('PENDING',c.session,row.record_id,request.request_id);
 let d;const end=Date.now()+20000;
 while(Date.now()<end){
  d=await c.call('POLL',{session:c.session,target_request_id:request.request_id});
  if(d.status==='DELIVERY')break;
  assert.equal(d.status,'PENDING');
  await new Promise(resolve=>setTimeout(resolve,10));
 }
 assert.equal(d.status,'DELIVERY');
 assert.equal(verifiedOffer(d.data,c.session,request.request_id,route).length,177120);
 console.log(JSON.stringify({status:'ACTUAL_PENDING_CLIENT_EXIT',pid:process.pid,record_id:row.record_id}));
 // Deliberately no ACK, STOP or CLOSE in this invocation: restart witness.
}else if(mode==='recover'){
 assert.equal(progress.value.status,'INTERRUPTED');
 assert.equal(c.session,null);
 const old=structuredClone(progress.value.session);
 const interrupted=progress.value.request_id;
 const stop=await c.call('STOP',{session:old});
 assert.equal(stop.status,'STOP');
 const closed=await c.call('CLOSE',{session:old});
 assert.equal(closed.status,'CLOSED');
 assert.equal(closed.data.exposure_count,0);
 assert.equal(closed.data.closure.connections_closed,19);
 await c.open();
 assert.notEqual(c.session.session_id,old.session_id);
 const stale=await c.call('POLL',{session:old,target_request_id:interrupted});
 assert.equal(stale.status,'REJECTED');
 const final=await c.close();
 assert.equal(final.data.exposure_count,0);
 assert.equal(final.data.closure.connections_closed,19);
 const saved=JSON.parse(readFileSync(progressFile,'utf8'));
 assert.deepEqual(Object.keys(saved).sort(),['record_id','request_id','session','status']);
 console.log(JSON.stringify({status:'ACTUAL_NEW_PROCESS_RECOVERY_PASS',pid:process.pid,prior_pending_exposures:0,stale_poll:'REJECTED',new_session:true,durable_fields:Object.keys(saved).sort(),closure:final.data.closure}));
}else throw Error('invalid mode');
