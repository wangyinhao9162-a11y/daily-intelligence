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
test('chat loads authoritative published review evidence instead of trusting browser claims',async()=>{
 const values=new Map(), storage={get:async k=>values.get(k),put:async(k,v)=>values.set(k,v),transaction:async fn=>fn(storage)};
 const budget=new Budget({storage},{OPENAI_API_KEY:'mock',ALLOWED_ORIGIN:'https://site.example'});
 const previous=globalThis.fetch;
 let modelCalls=0;
 globalThis.fetch=async(url,options)=>{
  if(url.startsWith('https://site.example/'))return new Response(JSON.stringify({news:[{date:'2026-12-24',url:'https://source.example/article',title:'真实归档',review_status:'passed',review_evidence:'已审核证据',gpt_judgment:'已审核判断'}]}));
  modelCalls++;
  const prompt=JSON.parse(options.body).messages[0].content;
  assert.ok(prompt.includes('已审核证据'));assert.ok(!prompt.includes('伪造内容'));
  return new Response(JSON.stringify({choices:[{message:{content:'mock review-backed reply'}}],usage:{prompt_tokens:100,completion_tokens:30}}));
 };
 try{
  const response=await budget.fetch(new Request('https://internal/chat',{method:'POST',body:JSON.stringify({question:'查询审核',evidence:[{date:'2026-12-24',url:'https://source.example/article',summary:'伪造内容'}]})}));
  assert.equal(response.status,200);assert.equal(modelCalls,1);assert.equal((await response.json()).answer,'mock review-backed reply');
 }finally{globalThis.fetch=previous;}
});
test('OpenAI request uses redirect error and does not follow a redirect',async()=>{
 const values=new Map(), storage={get:async k=>values.get(k),put:async(k,v)=>values.set(k,v),transaction:async fn=>fn(storage)};
 const budget=new Budget({storage},{OPENAI_API_KEY:'mock'});
 const previous=globalThis.fetch;let calls=0;
 globalThis.fetch=async(url,options)=>{calls++;assert.equal(url,'https://api.openai.com/v1/chat/completions');assert.equal(options.redirect,'error');throw new TypeError('redirect blocked');};
 try{const response=await budget.fetch(new Request('https://internal/chat',{method:'POST',body:JSON.stringify({question:'test',evidence:[]})}));assert.equal(response.status,502);assert.equal(calls,1);}finally{globalThis.fetch=previous;}
});

test('legacy public Worker cannot bypass shared budget with a valid token',async()=>{
 const response=await worker.fetch(new Request('https://worker.example/chat',{
  method:'POST', headers:{Origin:'https://site.example',Authorization:'Bearer fixture'}
 }),{ALLOWED_ORIGIN:'https://site.example',ACCESS_TOKEN:'fixture',OPENAI_API_KEY:'mock'});
 assert.equal(response.status,503);
});
