// Canonical AP02 Node transport for AP03 Consumer; no scoring or source paths.
import {TextDecoder} from 'node:util';
const check=(ok,reason)=>{if(!ok)throw Error(reason)};
export function commandClient(endpoint,headers={}, {lifecycleTimeout=135000, commandTimeout=20000}={}){
 const u=new URL(endpoint);
 check(u.protocol==='http:'&&['127.0.0.1','[::1]'].includes(u.hostname)&&!u.username&&!u.password,'loopback endpoint required');
 check(Number.isInteger(lifecycleTimeout)&&lifecycleTimeout>=1000&&lifecycleTimeout<=180000&&Number.isInteger(commandTimeout)&&commandTimeout>=1000&&commandTimeout<=180000,'bounded timeout required');
 return async req=>{
  const timeout=['OPEN','SWITCH','CLOSE','STOP','OBSERVE'].includes(req.op)?lifecycleTimeout:commandTimeout;
  const r=await fetch(u,{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify(req),redirect:'error',signal:AbortSignal.timeout(timeout)});
  const reader=r.body.getReader();let size=0,parts=[];
  try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;check(size<=12000000,'response too large');parts.push(value)}}finally{await reader.cancel()}
  return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(parts)));
 };
}
