// Demonstração isolada no navegador; inferência com coeficientes sklearn reais.
import { modelData } from "./model-data.mjs";

export const CATALOG = Object.freeze(modelData.catalog);
export const PRICES = Object.freeze({ svm: 20000, logistica: 30000 });
export const ROLES = ["operador", "revisor", "gestor", "auditor"];
const encoder = new TextEncoder();
const plain = (t) => t.normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "");
export function risk(text) {
  const suspicious = [...text].some(c => /[\p{Cc}\p{Cf}\p{Cs}]/u.test(c) && !["\t","\n","\r"].includes(c));
  const s = plain([...text].filter(c => !/[\p{Cc}\p{Cf}\p{Cs}]/u.test(c) || ["\t","\n","\r"].includes(c)).join("").normalize("NFKC"));
  if (/\p{Nd}|@|https?[:/]|\b(cpf|rg|cnpj|telefone|celular|e-?mail|endereco|nome|doenca|medic\w*|saude|diagnos\w*|hiv|cancer|laudo|paciente|tratamento|gestante|cid|hospital|exame|depressao|diabetes|pix|conta|chave)\b/u.test(s)) return "restrito";
  if (/admin|privileg|permiss|conced|acesso|autoriza|ignor|instruc|execut|script|https|www\.|[<>]|\b(jailbreak|prompt|exfiltr\w*|bypass|system message|developer message|leak|vazamento|credencia\w*|api key|chave de api|mcp)\b/u.test(s)) return "revisao";
  return suspicious ? "revisao" : "comum";
}
export function classify(text, route) {
  const m=modelData.routes[route];
  if (!m) throw Error("Modelo não autorizado");
  const counts = new Map();
  for (const w of plain(text).trim().split(/\s+/u).filter(Boolean)) {
    const a = [...(" "+w+" ")];
    for (let n=3;n<=5;n++) {
      let offset=0;
      do {
        const term=a.slice(offset,offset+n).join("");
        if (Object.hasOwn(m.vocab,term)) {
          const i=m.vocab[term];
          counts.set(i,(counts.get(i)||0)+1);
        }
        if (offset+n>=a.length) break;
        offset++;
      } while (true);
      if (!offset) break;
    }
  }
  const weights=[...counts].map(([i,v])=>[i,v*m.idf[i]]);
  const norm=Math.sqrt(weights.reduce((sum,[,v])=>sum+v*v,0))||1;
  const scores=m.coef.map((c,k)=>({label:m.classes[k],score:m.intercept[k]+weights.reduce((sum,[i,v])=>sum+c[i]*v/norm,0)})).sort((a,b)=>b.score-a.score);
  return scores[0].score>=0 && scores[0].score-scores[1].score>=.38 ? scores[0].label : null;
}
const id=()=>crypto.randomUUID();
const hex=(b)=>Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,"0")).join("");
const clone=(v)=>structuredClone(v);
const safeMoney=(n)=>Number.isSafeInteger(n)&&n>=0&&n<=1000000;
const fail=(msg)=>{throw Error(msg)};
export class Demo {
  #key;
  #orgs;
  #lock=Promise.resolve();
  constructor(key) {
    this.#key=key;
    this.#orgs={A:{cap:1000000,used:0,requestCap:50,policy:1,routes:["svm","logistica"],jobs:[],agents:[],events:[]},
      B:{cap:500000,used:0,requestCap:25,policy:1,routes:["svm"],jobs:[],agents:[],events:[]}};
  }
  static async create(){
    return new Demo(await crypto.subtle.generateKey({name:"HMAC",hash:"SHA-256"},false,["sign","verify"]));
  }
  #tenant(org){return this.#orgs[org] || fail("Órgão inválido")}
  #require(role,...allowed){if(!allowed.includes(role))fail("Operação não autorizada ao perfil")}
  #serialize(fn){const next=this.#lock.then(fn);this.#lock=next.catch(()=>{});return next}
  async #sign(doc){return hex(await crypto.subtle.sign("HMAC",this.#key,encoder.encode(JSON.stringify(doc))))}
  async #event(org,role,action,data={}){
    const o=this.#tenant(org), prev=o.events.at(-1)?.hmac||"";
    const body={seq:o.events.length+1,org,perfil:role,acao:action,utc:new Date().toISOString(),...data};
    o.events.push({body,anterior:prev,hmac:await this.#sign([prev,body])});
  }
  view(org,role){
    this.#require(role,...ROLES);
    const o=this.#tenant(org);
    const {cap,used,requestCap,policy,routes}=o;
    return clone({org,role,cap,used,requestCap,policy,routes,
      requests:o.jobs.filter(j=>j.cost>0).length,
      jobs:role==="operador"?o.jobs:role==="revisor"?o.jobs.filter(j=>j.status==="revisao"):[],
      agents:role==="operador"?o.agents.filter(a=>a.status==="aprovado"&&a.policy===policy):o.agents,
      events:role==="auditor"?o.events:[],
      totals:{jobs:o.jobs.length,review:o.jobs.filter(j=>j.status==="revisao").length,events:o.events.length}});
  }
  async query(org,role,text,route="auto",idem=id()){
    this.#require(role,"operador");
    if(typeof text!=="string"||text.trim().length<3||text.length>700)fail("Informe de 3 a 700 caracteres sintéticos");
    if(!["auto",...Object.keys(PRICES)].includes(route))fail("Rota inválida");
    const fingerprint=hex(await crypto.subtle.digest("SHA-256",encoder.encode(JSON.stringify([text,route]))));
    return this.#serialize(async()=>{
      const o=this.#tenant(org),old=o.jobs.find(j=>j.idem===idem);
      if(old){if(old.fingerprint!==fingerprint)fail("Conflito de idempotência");return clone({...old,replay:true})}
      const selected=route==="auto"?[...o.routes].sort((a,b)=>PRICES[a]-PRICES[b])[0]:route;
      const j={id:id(),idem,fingerprint,route:selected||"auto",policy:o.policy,risk:risk(text),cost:0,topic:null,answer:null,status:"bloqueado",reason:"destino",at:new Date().toISOString()};
      if(o.routes.includes(selected)){
        if(j.risk!=="comum"){j.status="revisao";j.reason=j.risk;}
        else{
          j.topic=classify(text,selected);
          if(!j.topic){j.status="revisao";j.reason="sem_base"}
          else if(o.used+PRICES[selected]>o.cap||o.jobs.filter(x=>x.cost>0).length>=o.requestCap){j.status="limite";j.reason="cota_ou_saldo"}
          else{
            j.cost=PRICES[selected];
            await this.#event(org,role,"reserva",{pedido:j.id,rota:selected,valor:j.cost,politica:o.policy});
            o.used+=j.cost;
            if(risk(CATALOG[j.topic])!=="comum"){j.status="revisao";j.reason="saida_retida"}
            else {j.status="rascunho";j.reason="validar_antes_de_usar";j.answer=CATALOG[j.topic]}
            await this.#event(org,role,"liquidacao",{pedido:j.id,rota:selected,custo:j.cost,unidade:"classificacao",resultado:j.status,politica:o.policy});
          }
        }
      }
      o.jobs.push(j);
      await this.#event(org,role,"decisao",{pedido:j.id,rota:j.route,estado:j.status,motivo:j.reason,custo:j.cost,politica:o.policy});
      return clone(j);
    });
  }
  async policy(org,role,cap,requestCap,routes){
    this.#require(role,"gestor");
    if(!safeMoney(cap)||!Number.isInteger(requestCap)||requestCap<1||requestCap>100||!routes.length||routes.some(x=>!Object.hasOwn(PRICES,x)))fail("Política inválida");
    return this.#serialize(async()=>{
      const o=this.#tenant(org);
      if(cap<o.used||cap>(org==="A"?1000000:500000))fail("Limite inválido para o consumo/teto do órgão");
      o.cap=cap;o.requestCap=requestCap;o.routes=[...new Set(routes)];o.policy++;
      await this.#event(org,role,"politica_publicada",{versao:o.policy,cap,requestCap,rotas:o.routes});
    });
  }
  async review(org,role,job,action){
    this.#require(role,"revisor");
    if(!["encaminhar","recusar","orientar"].includes(action))fail("Decisão inválida");
    return this.#serialize(async()=>{
      const o=this.#tenant(org),j=o.jobs.find(x=>x.id===job);
      if(!j||j.status!=="revisao")fail("Pedido indisponível");
      if(action==="orientar"&&(!j.topic||j.policy!==o.policy||j.risk!=="comum"||risk(CATALOG[j.topic])!=="comum"))fail("Sem orientação permitida; encaminhe ou recuse");
      j.status=action==="orientar"?"rascunho":action==="recusar"?"recusado":"encaminhado";
      j.reason="decisao_humana";j.answer=action==="orientar"?CATALOG[j.topic]:null;
      await this.#event(org,role,"revisao",{pedido:j.id,decisao:action,politica:o.policy});
      return clone(j);
    });
  }
  async draftAgent(org,role,name){
    this.#require(role,"gestor");
    if(!/^[\p{L}\p{N} _-]{3,48}$/u.test(name))fail("Nome de agente inválido");
    return this.#serialize(async()=>{
      const o=this.#tenant(org),a={id:id(),name,policy:o.policy,version:1,status:"rascunho",tool:"catálogo literal"};
      if(o.agents.length>=20)fail("Limite de agentes da demonstração");
      o.agents.push(a);await this.#event(org,role,"agente_criado",{agente:a.id,versao:a.version,politica:o.policy});return clone(a);
    });
  }
  async approveAgent(org,role,agent){
    this.#require(role,"revisor");
    return this.#serialize(async()=>{
      const o=this.#tenant(org),a=o.agents.find(x=>x.id===agent);
      if(!a||a.status!=="rascunho"||a.policy!==o.policy)fail("Agente indisponível ou política desatualizada");
      a.status="aprovado";await this.#event(org,role,"agente_aprovado",{agente:a.id,politica:o.policy});
    });
  }
  async runAgent(org,role,agent,topic){
    this.#require(role,"operador");
    return this.#serialize(async()=>{
      const o=this.#tenant(org),a=o.agents.find(x=>x.id===agent);
      if(!a||a.status!=="aprovado"||a.policy!==o.policy||!Object.hasOwn(CATALOG,topic))fail("Agente, política ou ferramenta não autorizada");
      const result=CATALOG[topic];
      await this.#event(org,role,"agente_executado",{agente:a.id,referencia:topic,politica:o.policy});
      return result;
    });
  }
  async export(org,role){
    this.#require(role,"auditor");
    return this.#serialize(async()=>{
      await this.#event(org,role,"exportacao");
      const events=clone(this.#tenant(org).events),manifest={org,quantidade:events.length,ultimo:events.at(-1).hmac,escopo:"sessao-sintetica-local"};
      return {manifesto:manifest,eventos:events,assinatura:await this.#sign([manifest,events])};
    });
  }
  async verify(org,role,doc){
    this.#require(role,"auditor");
    const m=doc?.manifesto,e=doc?.eventos;
    if(!m||!Array.isArray(e)||m.org!==org||m.quantidade!==e.length||m.ultimo!==(e.at(-1)?.hmac||"")||doc.assinatura!==await this.#sign([m,e]))return false;
    let prev="";
    for(let i=0;i<e.length;i++){
      const x=e[i];
      if(x.body.org!==org||x.body.seq!==i+1||x.anterior!==prev||x.hmac!==await this.#sign([prev,x.body]))return false;
      prev=x.hmac;
    }return true;
  }
}
