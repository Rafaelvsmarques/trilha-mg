/* Laboratório de cliente REST/JSON (Node >=20), sem APIs externas.
 * Simula o contrato que um BFF Java ou cliente Angular poderia consumir.
 * Use somente o banco temporário e os tokens sintéticos do guia.
 */
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';

const port = Number(process.env.TRILHA_LAB_PORT || 8000);
assert(Number.isInteger(port) && port > 0 && port <= 65535);
const base = 'http://127.0.0.1:' + port;
const a = process.env.TRILHA_TOKEN_A, b = process.env.TRILHA_TOKEN_B;
assert(a && b && a !== b, 'Use dois tokens sintéticos diferentes.');
async function call(path, token, opts = {}) {
  const headers = { ...(token ? { Authorization: 'Bearer ' + token } : {}), ...opts.headers };
  const r = await fetch(base + path, { ...opts, headers, redirect: 'error', signal: AbortSignal.timeout(15000) });
  return { status: r.status, body: await r.json() };
}
const health = await call('/health');
assert.equal(health.body.ok, true);
const api = await call('/openapi.json');
assert.equal(api.status, 200);
assert(api.body.paths['/v2/gateway/consultas']?.post);
assert(api.body.paths['/v1/painel']?.get);
assert.equal((await call('/v1/painel')).status, 401);
const beforeA = (await call('/v1/painel', a)).body;
const beforeB = (await call('/v1/painel', b)).body;
assert(beforeA.demo && beforeB.demo && beforeA.org === 'A' && beforeB.org === 'B');
assert(beforeA.consumo === 0 && beforeB.consumo === 0, 'Exige banco de laboratório novo.');
const key = randomUUID();
const opts = {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
  body: JSON.stringify({ finalidade: 'atendimento', texto: 'Como acompanhar meu protocolo?', rota: 'svm' }),
};
const first = await call('/v2/gateway/consultas', a, opts);
assert.equal(first.status, 200);
const repeat = await call('/v2/gateway/consultas', a, opts);
assert.equal(repeat.status, 200);
const afterA = (await call('/v1/painel', a)).body;
const afterB = (await call('/v1/painel', b)).body;
assert.equal(afterA.consumo - beforeA.consumo, 20000);
assert.equal(afterB.consumo, beforeB.consumo);
const denied = await call('/v2/gateway/consultas', b, {
  ...opts, headers: { ...opts.headers, 'Idempotency-Key': randomUUID() },
  body: JSON.stringify({ finalidade: 'atendimento', texto: 'Como acompanhar meu protocolo?', rota: 'logistica' }),
});
assert.equal(denied.status, 403);
assert.equal((await call('/v1/painel', b)).body.consumo, 0);
console.log(JSON.stringify({
  resultado: 'PASS', ambiente: 'HTTP loopback / dados sintéticos',
  health: true, openapi: true, sem_token: 401, consulta: 200,
  idempotencia: true, consumo_A_microrreais_ficticios: afterA.consumo,
  consumo_B_microrreais_ficticios: 0, rota_nao_autorizada_B: 403,
  chamadas_governamentais: 0,
}, null, 2));
