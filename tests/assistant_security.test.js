const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync('assets/assistant.js','utf8');
function setup(source) {
 const nodes = new Map(), calls=[];
 const context = vm.createContext({URL, document:{getElementById(id){if(!nodes.has(id))nodes.set(id,{value:'',addEventListener(){}});return nodes.get(id);}},fetch:async(url,options)=>{calls.push({url,options});return {};}});
 vm.runInContext(source, context);
 if(!nodes.has('token'))nodes.set('token',{value:''});nodes.get('token').value='synthetic-token';
 return {nodes,calls,invoke:()=>vm.runInContext('authorizedRequest({action:"ledger"})',context)};
}
test('unconfigured deployment fails closed, even with attacker-supplied endpoint',async()=>{
 const {nodes,calls,invoke}=setup(code);
 nodes.set('endpoint',{value:'https://attacker.invalid/'});
 await assert.rejects(invoke());assert.equal(calls.length,0);assert.equal(nodes.get('token').disabled,true);
});
test('configured endpoint is fixed and refuses redirect',async()=>{
 const {nodes,calls,invoke}=setup(code.replace("const WORKER_ENDPOINT = '';", "const WORKER_ENDPOINT = 'https://trusted.example/chat';"));
 nodes.set('endpoint',{value:'https://attacker.invalid/'});
 await invoke();assert.equal(calls.length,1);assert.equal(calls[0].url,'https://trusted.example/chat');assert.equal(calls[0].options.redirect,'error');assert.equal(calls[0].options.credentials,'omit');
});
