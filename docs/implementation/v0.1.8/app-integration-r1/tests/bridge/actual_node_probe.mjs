// Independent Node process using actual AP03 reference consumer and installed AP02 SDK.
import {readFileSync} from 'node:fs';
import {Consumer,Progress} from '../../examples/reference_consumer.mjs';
import {commandClient} from '../../bridge/command_client.mjs';
import assert from 'node:assert/strict';
const ready=JSON.parse(readFileSync(process.argv[2],'utf8'));
const progress=new Progress(process.argv[3]);
const c=new Consumer(commandClient(ready.endpoint,ready.headers),progress);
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
 const closed=await c.close();
 assert.equal(closed.data.closure.connections_closed,19);
 assert.equal(closed.data.closure.canonical_mutations,0);
 console.log(JSON.stringify({status:'ACTUAL_NODE_CONSUMER_PASS',bytes:177120,result_scope:result.scope,closure:closed.data.closure,progress:progress.value.status}));
}catch(e){
 if(c.session){try{await c.stop();await c.close()}catch{}}
 throw e;
}
