import test from 'node:test';
import assert from 'node:assert/strict';
import worker,{authorized,cost,Budget} from './index.js';
test('auth fails closed and cost correct',()=>{
 assert.equal(authorized('Bearer abc','abc'),true);
 assert.equal(authorized('Bearer abc',''),false);
 assert.equal(authorized('Bearer abd','abc'),false);
 assert.equal(cost(1000,200,1000),0.00581);
});
test('unauthorized request cannot call paid API',async()=>{
 const r=await worker.fetch(new Request('https://example.com',{method:'POST',headers:{Origin:'https://site.example'}}),{ALLOWED_ORIGIN:'https://site.example',ACCESS_TOKEN:'secret'});
 assert.equal(r.status,401);
});
test('budget reserves before API and stops excess requests',async()=>{
 const values=new Map();
 const storage={get:async k=>values.get(k),put:async(k,v)=>values.set(k,v),transaction:async fn=>fn(storage),list:async ({prefix})=>new Map([...values].filter(([k])=>k.startsWith(prefix)))};
 const budget=new Budget({storage},{OPENAI_API_KEY:'mock'});
 const original=globalThis.fetch;
 let calls=0;
 globalThis.fetch=async()=>{calls++;return new Response(JSON.stringify({choices:[{message:{content:'mock answer'}}],usage:{prompt_tokens:1000,completion_tokens:1000,prompt_tokens_details:{cached_tokens:200}}}));};
 try{
  let blocked=false;
  for(let i=0;i<20;i++){
   const result=await budget.fetch(new Request('https://internal/chat',{method:'POST',body:JSON.stringify({question:'test',evidence:[]})}));
   if(result.status===429){blocked=true;break;}
   assert.equal(result.status,200);
   const data=await result.json();assert.equal(data.answer,'mock answer');assert.equal(data.tokens,2000);
  }
  assert.equal(blocked,true);assert.ok(calls<10);
  const ledger=await budget.fetch(new Request('https://internal/chat',{method:'POST',body:JSON.stringify({action:'ledger'})}));
  const records=await ledger.json();assert.equal(records.records.length,calls);assert.ok(records.records.every(r=>r.status==='success'&&r.price.input===1));
 }finally{globalThis.fetch=original;}
});
