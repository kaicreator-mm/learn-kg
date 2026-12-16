// Actual independent Node process: byte validation, correlated ACK, cancellation.
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const url='http://127.0.0.1:'+process.argv[2];
async function post(path,obj,status){const r=await fetch(url+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(obj)});assert.equal(r.status,status);return r.json()}
async function get(path){const r=await fetch(url+path);assert.equal(r.status,200);return r.json()}
async function poll(fn){for(let i=0;i<160;i++){const v=await fn();if(v)return v;await new Promise(r=>setTimeout(r,100))}throw Error('timeout')}
async function pending(){return poll(async()=> (await get('/pending')).pending)}
async function result(id){return poll(async()=>{const x=await get('/results');assert.equal(x.fatal,null);return x.finished[id]})}
function bytes(p){const b=Buffer.from(p.payload,'base64');assert.equal(b.length,p.ticket.bytes);assert.equal(createHash('sha256').update(b).digest('hex'),p.ticket.payload_sha256);return b}
await post('/start',{request_id:'ok',role:'SUPPORT'},202);
let p=await pending();assert.equal(p.ticket.role,'SUPPORT');assert.equal(bytes(p).length,177120);
await post('/ack',{...p.ticket,payload_sha256:'f'.repeat(64)},409);
assert.equal((await get('/results')).finished.ok,undefined);
await post('/ack',p.ticket,200);
let x=await result('ok');assert.equal(x.status,'PRESENTABLE');assert.equal(x.exposures,1);
await post('/ack',p.ticket,409);
await post('/start',{request_id:'ok',role:'SUPPORT'},409);
await post('/start',{request_id:'cancel',role:'INDEPENDENT'},202);
let p2=await pending();bytes(p2);assert.notEqual(p2.ticket.delivery_id,p.ticket.delivery_id);assert.equal(p2.ticket.role,'INDEPENDENT');
await post('/ack',p.ticket,409);
await post('/stop',{session:p2.ticket.session,generation:p2.ticket.generation},202);
await post('/ack',p2.ticket,409);
x=await result('cancel');assert.equal(x.status,'HOLD');assert.equal(x.exposures,1);
assert.equal((await result('stop')).status,'STOP');
await post('/start',{request_id:'after-stop',role:'SUPPORT'},409);
console.log(JSON.stringify({status:'CLIENT_PASS',actual_bytes:177120,wrong_digest:'REJECTED',duplicate:'REJECTED',stale:'REJECTED',cancel:'HOLD',late_ack:'REJECTED',after_stop:'REJECTED',native:'NOT_RUN'}));
