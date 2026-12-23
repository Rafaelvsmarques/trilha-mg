import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { Demo, classify, risk } from "../docs/online/engine.mjs";
const fixtures=JSON.parse(await readFile(new URL("../docs/online/model-fixtures.json",import.meta.url),"utf8"));
let parity=0;
for(const f of fixtures){
  assert.equal(risk(f.text),f.risk,f.text);
  for(const r of ["svm","logistica"]){assert.equal(classify(f.text,r),f[r],f.text+" "+r);parity++}
}
const d=await Demo.create(),q=()=>d.view("A","operador");
const j=await d.query("A","operador","Como acompanhar meu protocolo?","auto","id");
assert.equal(j.status,"rascunho");assert.equal(j.cost,20000);assert.equal(q().used,20000);
assert.equal((await d.query("A","operador","Como acompanhar meu protocolo?","auto","id")).replay,true);
assert.equal(q().used,20000);
await assert.rejects(d.query("A","operador","redefinir senha","auto","id"));
const restricted=await d.query("A","operador","Corrigir cadastro com CPF 000.000.000-00");
assert.equal(restricted.status,"revisao");assert.equal(restricted.cost,0);
await assert.rejects(d.review("B","revisor",restricted.id,"recusar"));
await assert.rejects(d.review("A","operador",restricted.id,"recusar"));
await d.review("A","revisor",restricted.id,"encaminhar");
assert.equal(q().jobs[1].status,"encaminhado");
assert.equal(d.view("B","operador").used,0);
assert.equal((await d.query("B","operador","redefinir senha","logistica")).status,"bloqueado");
await d.policy("A","gestor",20000,2,["svm"]);
assert.equal((await d.query("A","operador","redefinir senha")).status,"limite");
const a=await d.draftAgent("A","gestor","Agente de protocolo");
await assert.rejects(d.runAgent("A","operador",a.id,"protocolo"));
await d.approveAgent("A","revisor",a.id);
assert.equal(typeof await d.runAgent("A","operador",a.id,"protocolo"),"string");
await d.policy("A","gestor",20000,2,["svm"]);
assert.equal(q().agents.length,0);
await assert.rejects(d.runAgent("A","operador",a.id,"protocolo"));
const doc=await d.export("A","auditor");
assert.equal(await d.verify("A","auditor",doc),true);
assert.equal(await d.verify("B","auditor",doc),false);
assert.equal(JSON.stringify(doc).includes("000.000.000-00"),false);
doc.eventos[0].body.acao="alterado";
assert.equal(await d.verify("A","auditor",doc),false);
const fresh=await Demo.create();assert.equal(fresh.view("A","operador").jobs.length,0);
console.log("Paridade com Python:",parity,"classificações e",fixtures.length,"guardrails; fluxos de governança aprovados.");

import { calculateProjection } from "../docs/online/projection.mjs";

// The illustrative calculator never changes a Demo instance or an audit event.
const forecast=calculateProjection(150000,50000,80);
assert.equal(forecast.costMicros,1100000000);
assert.equal(forecast.remainingMicros,400000000);
assert.equal(forecast.svmCount,40000);
assert.equal(forecast.logisticCount,10000);
assert.equal(forecast.threshold,50);
assert.equal(calculateProjection(100,50,100).threshold,100);
assert.equal(calculateProjection(100,45,100).threshold,90);
assert.equal(calculateProjection(100,40,100).threshold,80);
assert.equal(calculateProjection(100,25,100).threshold,50);
assert.equal(calculateProjection(100,24,100).threshold,0);
assert.equal(calculateProjection(0,1,0).utilization,null);
assert.equal(calculateProjection(0,1,0).remainingMicros,-30000);
assert.equal(calculateProjection(100,0,0).costMicros,0);
assert.throws(()=>calculateProjection(-1,100,80));
assert.throws(()=>calculateProjection(150000,0.5,80));
assert.throws(()=>calculateProjection(150000,100,101));
assert.throws(()=>calculateProjection(100000001,100,80));
assert.throws(()=>calculateProjection(1,1000001,80));

// Concurrent local classification requests: unique keys, isolated tenants, budget/cota and HMAC.
const nearest=(values,p)=>[...values].sort((a,b)=>a-b)[Math.ceil(values.length*p)-1];
for (const count of [10,50,100]) {
  const trial=await Demo.create(), durations=[];
  const results=await Promise.all(Array.from({length:count},async (_,i)=>{
    const started=performance.now();
    const job=await trial.query("A","operador","Como acompanhar meu protocolo?","svm","load-"+i);
    durations.push(performance.now()-started);
    return job;
  }));
  const view=trial.view("A","operador");
  const charged=results.filter(job=>job.cost>0).length;
  const denied=results.filter(job=>job.status==="limite").length;
  assert.equal(charged,Math.min(count,50));
  assert.equal(denied,Math.max(0,count-50));
  assert.equal(view.used,charged*20000);
  assert.equal(Math.max(0,view.used-view.cap),0);
  assert.equal(trial.view("B","operador").used,0);
  assert.equal(trial.view("B","operador").jobs.length,0);
  assert.equal(await trial.verify("A","auditor",await trial.export("A","auditor")),true);
  console.log("Carga JS sintética:",count,"concorrentes;",charged,"debitadas;",denied,"bloqueadas; overshoot=0; p50/p95/p99 ms:",[.5,.95,.99].map(p=>nearest(durations,p).toFixed(2)).join("/"));
}
const riskTime=fixtures.map(f=>{
  const started=performance.now();
  assert.equal(risk(f.text),f.risk);
  return performance.now()-started;
});
console.log("Guardrails do conjunto existente:",fixtures.length,"casos; p50/p95 ms:",[.5,.95].map(p=>nearest(riskTime,p).toFixed(4)).join("/"),"— não é teste cego nem medição de produção.");


import { runJuryChecks } from "../docs/online/jury-check.mjs";
const jury=await runJuryChecks();
assert.equal(jury.length,7);
assert.ok(jury.every(result=>result.passed),JSON.stringify(jury));
console.log("Bateria interativa:",jury.length,"ensaios conformes.");
