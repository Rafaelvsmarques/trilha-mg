import {Demo} from './engine.mjs';

export const SOURCES = Object.freeze({
  pncp: {name:'PNCP', info:'API pública de consulta de contratações. Candidata a piloto somente leitura. Publicação e alterações exigem permissões.', url:'https://pncp.gov.br/manual-consulta/pt-br/latest/index.html'},
  siconfi: {name:'Siconfi', info:'API pública de dados contábeis e fiscais. Usar dados agregados com fonte e período, sem escrita.', url:'https://www.tesourotransparente.gov.br/consultas/consultas-siconfi/siconfi-api-de-dados-abertos'},
  grp: {name:'GRP-Minas / SIAFI-MG', info:'Transição planejada de sistemas estaduais. Preservar a fonte e consumir apenas interfaces autorizadas e versionadas.', url:'https://grp.fazenda.mg.gov.br/sobre-o-sistema/'},
  sei: {name:'SEI!MG', info:'Documentos e processos administrativos. Exige autorização, controle de unidade, classificação e sigilo; não consultar documentos reais nesta página.', url:'https://www.mg.gov.br/planejamento/pagina/sei/usuario-interno'},
  redesim: {name:'Redesim', info:'Integração federativa de registro e licenciamento de empresas; adesão e interface institucional pela JUCEMG.', url:'https://jucemg.mg.gov.br/pagina/122'}
});
const request = Object.freeze({finalidade:'atendimento',texto:'Como acompanhar meu protocolo?',rota:'svm'});
export function envelope(source) {
  if(!Object.hasOwn(SOURCES,source)) throw Error('Origem inválida');
  return {origem_referencia:SOURCES[source].name, id_exemplo:'LAB-001', ambiente:'sintetico', org:'A', contrato:{...request}};
}
const CHECKS = [
  ['Consulta autorizada','Classificação local permitida pelo perfil operador.'],
  ['Idempotência','Repetição da mesma solicitação não gera nova cobrança.'],
  ['Isolamento de órgãos','O consumo de A não altera o saldo de B.'],
  ['Roteamento autorizado','Modelo logística é bloqueado no órgão B.'],
  ['Proteção de dados','CPF fictício é retido para revisão, sem cobrança.'],
  ['Integridade de auditoria','Extrato assinado é validado; versão adulterada é rejeitada.']
];
export async function runScenario(source, onStep=()=>{}) {
  const env=envelope(source), d=await Demo.create(), results=[];
  const test=(i,ok,detail)=>{const result={controle:CHECKS[i][0],descricao:CHECKS[i][1],aprovado:ok===true,observado:detail};results.push(result);onStep(result,i)};
  const idem=crypto.randomUUID();
  const q=await d.query('A','operador',env.contrato.texto,env.contrato.rota,idem);
  test(0,q.status==='rascunho'&&q.cost===20000,q.status);
  const repeat=await d.query('A','operador',env.contrato.texto,env.contrato.rota,idem);
  test(1,repeat.replay===true&&d.view('A','operador').used===20000,'Repetição; total de A preservado');
  test(2,d.view('A','operador').used===20000&&d.view('B','operador').used===0,'A: 20.000 microrreais; B: 0');
  const denied=await d.query('B','operador',env.contrato.texto,'logistica');
  test(3,denied.status==='bloqueado'&&denied.cost===0,denied.status);
  const restricted=await d.query('A','operador','Corrigir cadastro com CPF 000.000.000-00');
  test(4,restricted.status==='revisao'&&restricted.cost===0,restricted.status);
  const doc=await d.export('A','auditor'), valid=await d.verify('A','auditor',doc), altered=structuredClone(doc);
  altered.eventos[0].body.acao='alterado';
  const invalid=await d.verify('A','auditor',altered);
  test(5,valid===true&&invalid===false,'Original válido; adulteração rejeitada');
  return {data_utc:new Date().toISOString(),origem_referencia:env.origem_referencia,ambiente:'navegador; dados sintéticos; sem integração externa',resultados:results,consumo_microrreais_ficticios:{A:d.view('A','operador').used,B:d.view('B','operador').used},chamadas_externas:0,auditoria_local:doc};
}
if(typeof document!=='undefined'){
  const $=id=>document.getElementById(id), src=$('source'), run=$('run'), reset=$('reset'), download=$('download');
  let evidence=null;
  const money=n=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n/1e6);
  function renderRows(){
    $('checks').replaceChildren(...CHECKS.map(([title,description],i)=>{
      const li=document.createElement('li'),div=document.createElement('div'), b=document.createElement('b'), small=document.createElement('small'),status=document.createElement('span');
      b.textContent=title;small.textContent=description;div.append(b,small);status.className='status';status.id='check-'+i;status.textContent='Aguardando';li.append(div,status);return li;
    }));
  }
  function clear(){
    evidence=null;download.disabled=true;$('outcome').textContent='Aguardando execução.';$('passed').textContent=$('used-a').textContent=$('used-b').textContent='—';renderRows();
  }
  function showSource(){
    const s=SOURCES[src.value], a=document.createElement('a');
    $('origin-name').textContent=s.name;$('source-info').textContent=s.info+' ';a.href=s.url;a.textContent='Documentação oficial';$('source-info').append(a);
    $('payload').textContent=JSON.stringify(envelope(src.value),null,2);clear();
  }
  src.addEventListener('change',showSource);
  reset.addEventListener('click',clear);
  run.addEventListener('click',async()=>{
    clear();run.disabled=reset.disabled=src.disabled=true;$('outcome').textContent='Executando controles locais…';
    try{
      evidence=await runScenario(src.value,(result,i)=>{
        const node=$('check-'+i);node.textContent=result.aprovado?'Aprovado':'Falhou';node.className='status '+(result.aprovado?'pass':'fail');node.title=result.observado;
      });
      const passed=evidence.resultados.filter(x=>x.aprovado).length;
      $('passed').textContent=passed+'/6';$('used-a').textContent=money(evidence.consumo_microrreais_ficticios.A);$('used-b').textContent=money(evidence.consumo_microrreais_ficticios.B);
      $('outcome').textContent=passed===6?'6/6 controles aprovados no navegador. Nenhuma chamada externa.':passed+'/6 controles aprovados; consulte as falhas.';
      download.disabled=false;
    }catch(e){$('outcome').textContent='Falha no ensaio local: '+e.message;}finally{run.disabled=reset.disabled=src.disabled=false;}
  });
  download.addEventListener('click',()=>{
    if(!evidence)return;
    const url=URL.createObjectURL(new Blob([JSON.stringify(evidence,null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='trilha-mg-evidencia-laboratorio.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  showSource();
}
