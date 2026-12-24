const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
test('research entry exposes no credential input or remote submission path',()=>{
 const html=fs.readFileSync('assistant.html','utf8');
 const js=fs.readFileSync('assets/assistant.js','utf8');
 assert.doesNotMatch(html,/type="password"|id="endpoint"/);
 assert.doesNotMatch(js,/Authorization|WORKER_ENDPOINT|api\.openai\.com/);
 assert.deepEqual([...js.matchAll(/fetch\('([^']+)'/g)].map(match=>match[1]),['reports/workbench.json']);
});
