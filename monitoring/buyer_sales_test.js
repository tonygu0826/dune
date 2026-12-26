// Offline test. Run node --test monitoring/buyer_sales_test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const read = file => fs.readFileSync(path.join(__dirname, file), "utf8");
const code = read("buyer_sales.js");
const allowedSQL = read("private-sales.md").replace(/\s+/g, " ");

async function simulate(iso, fail = false) {
  const bounds = [];
  const cloudflare = {
    async request(req) {
      if (req.method === "GET" && req.path === "/accounts/test/d1/database") {
        const name = req.query.name;
        return {result: [{name, uuid:name}]};
      }
      if (req.method !== "POST") throw Error("unexpected API method");
      const browser = req.path.endsWith("/dune-site-insights/query");
      if (fail && browser) throw Error("missing browser access");
      return {result: req.body.batch.map(({sql,params}) => {
        assert.ok(allowedSQL.includes(sql));
        if (!browser) {
          assert.ok(req.path.endsWith("/dune-enquiry-records/query"));
          bounds.push(params.map(Number));
          return {success:true, results:[]};
        }
        return {success:true, results:[
          {market:"CA",event:"visitor",n:4}, {market:"CA",event:"accepted",n:1},
          {market:"US",event:"view",n:6}]};
      })};
    }
  };
  const result = await vm.runInNewContext("(" + code + ")()", {
    accountId:"test", cloudflare, Date:class extends Date {static now(){return Date.parse(iso);}}
  });
  return {bounds, windows:result.windows};
}

test("partial history and no fabricated denominator", async () => {
  const {windows:w} = await simulate("2026-12-26T14:00:00Z");
  assert.equal(w[0].through,"2026-12-25");
  assert.equal(w[0].browser.CA.visitor,28);
  assert.equal(w[0].browser.CA.acceptedPct,25);
  assert.equal(w[0].browser.US.acceptedPct,null);
  assert.equal(w[1].eligibleDays,6);
  assert.equal(w[2].eligibleDays,13);
  assert.equal(w[3].leads,null);
  assert.equal(w[3].browser,null);
});

test("separate midnight conversion across both DST transitions", async () => {
  for (const [day,hours] of [["2027-03-15",167],["2027-11-08",169]]) {
    const {bounds:b, windows:w} = await simulate(day+"T13:00:00Z");
    assert.equal(b.length,4);
    assert.equal(b[0][1]-b[0][0],hours*3600);
    assert.equal(b[0][0],b[1][1]);
    assert.equal(b[2][0],b[3][1]);
    assert.equal(w[2].browser.CA.visitor,112);
    assert.equal(w[3].browser.CA.visitor,112);
  }
});

test("failed browser queries preserve separate stored counts", async () => {
  const {windows:w}=await simulate("2027-02-15T14:00:00Z",true);
  assert.ok(w.every(x=>x.browser===null && x.leads.globalStored===0));
});
