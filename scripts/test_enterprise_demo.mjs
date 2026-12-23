import assert from 'node:assert/strict';
import {SOURCES,runScenario} from '../docs/online/enterprise.mjs';
for(const source of Object.keys(SOURCES)){
 const result=await runScenario(source);
 assert.equal(result.resultados.length,6);
 assert(result.resultados.every(x=>x.aprovado),source);
 assert.deepEqual(result.consumo_microrreais_ficticios,{A:20000,B:0});
 assert.equal(result.chamadas_externas,0);
 console.log(source,'6/6 aprovados');
}
await assert.rejects(runScenario('fonte-invalida'));
