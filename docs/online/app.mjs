import { Demo, CATALOG } from "./engine.mjs";
const el = id=>document.getElementById(id);
const money=n=>new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL",minimumFractionDigits:2,maximumFractionDigits:6}).format(n/1000000);
const labels={rascunho:"Rascunho autorizado",revisao:"Retido para revisão",limite:"Limite atingido",bloqueado:"Bloqueado pela política",encaminhado:"Encaminhado",recusado:"Recusado"};
const reasons={restrito:"Dado ou termo sensível",revisao:"Instrução suspeita",sem_base:"Sem confiança suficiente",saldo:"Saldo insuficiente",cota_ou_saldo:"Cota ou orçamento insuficiente",destino:"Modelo não autorizado",saida_retida:"Saída retida",validar_antes_de_usar:"Requer validação humana",decisao_humana:"Decisão humana"};
const state=()=>({org:el("org").value,role:el("role").value});
let demo, last=null, result=null, exported=null, busy=false;
function notify(message,error=false){el("notice").textContent=message;el("notice").classList.toggle("error",error)}
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
function list(target,items,empty,draw){const n=el(target);n.replaceChildren();if(!items.length){n.append(node("p",empty,"hint"));return}for(const item of items){const r=node("div",undefined,"item");draw(r,item);n.append(r)}}
function button(label,fn){const b=node("button",label);b.type="button";b.onclick=()=>execute(fn);return b}
function showResult(j){
  const r=el("result");r.replaceChildren();
  if(!j){r.append(node("p","Escolha um exemplo e processe uma consulta."));return}
  r.append(node("p",labels[j.status]||j.status,"tag"),node("p",reasons[j.reason]||j.reason));
  if(j.answer)r.append(node("p",j.answer));
  r.append(node("p","Modelo: "+j.route+" · Custo: "+money(j.cost)));
  if(j.topic)r.append(node("p","Referência: "+j.topic));
  r.append(node("p","Pedido: "+j.id,"hint"));
  if(j.replay)r.append(node("p","Repetição idempotente: nenhuma cobrança adicional.","tag"));
}
function refresh(){
  const {org,role}=state(),v=demo.view(org,role);
  el("cap").textContent=money(v.cap);el("used").textContent=money(v.used);el("available").textContent=money(v.cap-v.used);el("jobs").textContent=v.totals.jobs;
  el("requests").textContent=v.requests+" / "+v.requestCap+" classificações";el("policy").textContent="Política v"+v.policy;el("review-count").textContent=v.totals.review+" aguardando revisão";
  const p=v.cap?Math.round(v.used*100/v.cap):0;el("percent").textContent=p+"%";el("utilization").value=Math.min(p,100);
  for(const [r,section] of Object.entries({operador:"operator",revisor:"reviewer",gestor:"manager",auditor:"auditor"}))el(section).hidden=r!==role;
  if(role==="operador"){
    showResult(result?.org===org?result.job:null);
    el("replay").disabled=last?.org!==org;
    list("history",[...v.jobs].reverse(),"Nenhuma consulta para este órgão.",(n,j)=>{n.append(node("h4",labels[j.status]||j.status),node("p",j.route+" · "+money(j.cost)+" · "+j.id.slice(0,8)),button("Ver decisão",()=>{result={org,job:j};showResult(j)}))});
    list("operator-agents",v.agents,"Nenhum agente aprovado. Crie como gestor e aprove como revisor.",(n,a)=>{n.append(node("h4",a.name),node("p","Aprovado · política v"+a.policy));const select=node("select");select.setAttribute("aria-label","Referência do catálogo");for(const k of Object.keys(CATALOG)){const opt=node("option",k);opt.value=k;select.append(opt)}n.append(select,button("Executar agente",async()=>{const answer=await demo.runAgent(org,role,a.id,select.value);notify("Agente executado: "+answer)}))});
  }else if(role==="revisor"){
    list("queue",v.jobs,"Fila vazia.",(n,j)=>{n.append(node("h4",reasons[j.reason]||j.reason),node("p","Pedido "+j.id.slice(0,8)+" · política v"+j.policy));for(const action of ["encaminhar","recusar",...(j.topic&&j.risk==="comum"&&j.policy===v.policy?["orientar"]:[])])n.append(button(action[0].toUpperCase()+action.slice(1),async()=>{await demo.review(org,role,j.id,action);result=null;notify("Decisão registrada.")}))});
    list("review-agents",v.agents,"Nenhum agente disponível.",(n,a)=>{n.append(node("h4",a.name),node("p",a.policy!==v.policy?"Política desatualizada":a.status));if(a.status==="rascunho"&&a.policy===v.policy)n.append(button("Aprovar",async()=>{await demo.approveAgent(org,role,a.id);notify("Agente aprovado.")}))});
  }else if(role==="gestor"){
    el("limit").max=org==="A"?1000000:500000;el("limit").min=v.used;el("limit").value=v.cap;el("request-limit").value=v.requestCap;el("allow-svm").checked=v.routes.includes("svm");el("allow-logistica").checked=v.routes.includes("logistica");
    list("manager-agents",v.agents,"Nenhum agente criado.",(n,a)=>n.append(node("h4",a.name),node("p",a.policy!==v.policy?"Política desatualizada":a.status)));
  }else if(role==="auditor"){
    list("events",[...v.events].reverse(),"Nenhum evento neste órgão.",(n,e)=>n.append(node("h4",e.body.acao+" · #"+e.body.seq),node("p",e.body.perfil+" · "+e.body.utc),node("p",JSON.stringify(e.body)),node("code",e.hmac)));
  }
}
async function execute(fn){if(!demo||busy)return;busy=true;try{await fn();refresh()}catch(err){notify(err.message,true)}finally{busy=false}}
el("query").onsubmit=e=>{e.preventDefault();execute(async()=>{const {org,role}=state(),text=el("text").value,route=el("route").value,idem=crypto.randomUUID();const job=await demo.query(org,role,text,route,idem);last={org,text,route,idem};result={org,job};notify("Consulta processada.")})};
el("replay").onclick=()=>execute(async()=>{const {org,role}=state();if(last?.org!==org)return;const job=await demo.query(org,role,last.text,last.route,last.idem);result={org,job};notify("Requisição repetida sem nova cobrança.")});
for(const b of document.querySelectorAll("[data-sample]"))b.onclick=()=>{el("text").value=b.dataset.sample;el("text").focus()};
for(const id of ["org","role"])el(id).onchange=()=>{if(demo){result=null;exported=null;el("audit-result").textContent="Aguardando verificação.";notify("Perfil ou organização selecionado.");refresh()}};
el("reset").onclick=()=>execute(async()=>{if(!confirm("Reiniciar e apagar todos os dados fictícios desta sessão?"))return;demo=await Demo.create();last=result=exported=null;el("audit-result").textContent="Aguardando verificação.";notify("Sessão reiniciada.")});
el("policy-form").onsubmit=e=>{e.preventDefault();execute(async()=>{const {org,role}=state();await demo.policy(org,role,Number(el("limit").value),Number(el("request-limit").value),["svm","logistica"].filter(r=>el("allow-"+r).checked));result=last=null;notify("Política publicada; aprovações anteriores ficam desatualizadas.")})};
el("agent-form").onsubmit=e=>{e.preventDefault();execute(async()=>{let {org,role}=state();await demo.draftAgent(org,role,el("agent-name").value.trim());notify("Rascunho criado. Troque para o perfil revisor.")})};
el("verify").onclick=()=>execute(async()=>{const {org,role}=state();exported=await demo.export(org,role);const ok=await demo.verify(org,role,exported);el("audit-result").textContent=ok?"Integridade verificada: cadeia HMAC e manifesto válidos nesta sessão.":"Falha de integridade.";notify("Verificação concluída.")});
el("export").onclick=()=>execute(async()=>{const {org,role}=state();exported=await demo.export(org,role);const url=URL.createObjectURL(new Blob([JSON.stringify(exported,null,2)],{type:"application/json"}));const a=node("a");a.href=url;a.download="trilha-mg-"+org+"-extrato.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notify("Extrato assinado exportado.")});
el("import").onchange=()=>execute(async()=>{const f=el("import").files[0];if(!f)return;if(f.size>2000000)throw Error("Arquivo acima do limite de 2 MB");const {org,role}=state();const ok=await demo.verify(org,role,JSON.parse(await f.text()));el("audit-result").textContent=ok?"Extrato desta sessão íntegro.":"Extrato não íntegro ou pertence a outra sessão/órgão.";el("import").value="";notify("Conferência concluída.")});
try{demo=await Demo.create();refresh();notify("Laboratório pronto. Nenhuma chamada externa de IA.")}catch{notify("A demonstração exige navegador moderno com Web Crypto e HTTPS.",true)}
