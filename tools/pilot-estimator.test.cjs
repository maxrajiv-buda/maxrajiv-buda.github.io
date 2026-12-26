const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { estimate, resultText, initialize } = require("../assets/pilot-estimator.js");
const base = {count:"40",current:"15",observed:"9",hourly:"",currency:"INR"};
test("example computes four hours less, blank cost stays omitted", () => {
  const v=estimate(base); assert.equal(v.hours,4); assert.equal(v.equivalent,null);
  assert.match(resultText(v),/4 hours\/month less time/); assert.doesNotMatch(resultText(v),/equivalent/);
});
test("optional labour equivalent uses entered currency and rate", () => {
  const v=estimate({...base,hourly:"30.50",currency:"CAD"}); assert.equal(v.equivalent,122);
  assert.match(resultText(v),/122\.00/); assert.match(resultText(v),/Hypothetical only/);
});
test("slower comparison reports additional time, not savings", () => {
  const v=estimate({...base,current:"9",observed:"15",hourly:"20"}); assert.equal(v.hours,-4); assert.equal(v.equivalent,-80);
  assert.match(resultText(v),/4 hours\/month additional time/); assert.match(resultText(v),/Additional labour-time equivalent/);
});
test("zero difference and zero rate are visible", () => {
  const v=estimate({...base,current:"0",observed:"0",hourly:"0",currency:"JPY"});
  assert.equal(v.hours,0); assert.equal(v.equivalent,0); assert.match(resultText(v),/No monthly time difference/);
});
test("reject blank, zero, decimal and out-of-range monthly count", () => {
  for(const count of ["","0","1.2","100001","1e2","-1","NaN"]) assert.ok(estimate({...base,count}).error,count);
});
test("reject blank, negative, excessive or overprecision timing", () => {
  for(const current of ["","-1","1440.01","0.001","Infinity","x"]) assert.ok(estimate({...base,current}).error,current);
  assert.ok(estimate({...base,observed:""}).error);
});
test("reject invalid currency and malformed hourly costs", () => {
  for(const hourly of ["-1","100000.01","12.345","x","1e3"]) assert.ok(estimate({...base,hourly}).error,hourly);
  assert.ok(estimate({...base,currency:"BAD"}).error);
});
test("bound inputs keep finite arithmetic", () => {
  const v=estimate({count:"100000",current:"1440",observed:"0",hourly:"100000",currency:"USD"});
  assert.equal(v.hours,2400000);assert.equal(v.equivalent,240000000000);
});
test("controls calculate, load example, invalidate and reset", () => {
  function el() { return {value:"",textContent:"",handlers:{},addEventListener(k,fn){this.handlers[k]=fn;}}; }
  const fields=Object.fromEntries(["count","current","observed","hourly","currency"].map(k=>[k,el()]));
  fields.currency.value="INR";const buttons=Object.fromEntries(["calculate","example","clear"].map(k=>[k,el()]));
  const result=el(); const panel={dataset:{example:"40,15,9"},querySelector(s){if(s==="[data-result]")return result;const m=s.match(/\[data-(field|action)="(.+)"\]/);return (m[1]==="field"?fields:buttons)[m[2]];}};
  initialize(panel);
  buttons.calculate.handlers.click();assert.match(result.textContent,/Enter a whole monthly volume/);
  buttons.example.handlers.click();assert.match(result.textContent,/4 hours\/month less time/);
  fields.hourly.value="100";fields.hourly.handlers.input();assert.match(result.textContent,/Inputs changed/);
  buttons.calculate.handlers.click();assert.match(result.textContent,/400\.00/);
  buttons.clear.handlers.click();assert.equal(fields.count.value,"");assert.equal(fields.currency.value,"INR");assert.match(result.textContent,/Cleared/);
});
test("calculator contains no networking or browser persistence API", () => {
  const text=fs.readFileSync(require.resolve("../assets/pilot-estimator.js"),"utf8");
  assert.doesNotMatch(text,/\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|localStorage|sessionStorage|indexedDB)\b/);
});
