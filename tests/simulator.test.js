const assert = require("node:assert/strict");
const {softwareResult, vppResult} = require("../assets/simulator.js");

assert.deepEqual(
  softwareResult({clients: 5, contract: 150, service: 20, cost: 45, fixed: 300}),
  {revenue: 850, profit: 212.5, recurring: 100, breakEven: 3}
);
assert.equal(softwareResult({clients: 1, contract: 100, service: 0, cost: 100, fixed: 5}).breakEven, null);

const inputs = {signed: 25, availability: 65, calls: 40, hours: 2, performance: 85,
  price: 1.5, arbitrage: 40, share: 55, opex: 50, capex: 200};
const result = vppResult(inputs);
assert.equal(result.response, 165.75);
assert.equal(result.profit.toFixed(2), "63.16");
assert.equal(result.payback.toFixed(2), "3.17");
assert.equal(vppResult({...inputs, calls: 0}).payback, null);
