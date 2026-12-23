import { runJuryChecks } from "./jury-check.mjs";

const button=document.getElementById("jury-run");
const list=document.getElementById("jury-results");
const status=document.getElementById("jury-status");
button.addEventListener("click",async()=>{
  button.disabled=true;
  list.replaceChildren();
  status.textContent="Executando sete ensaios independentes…";
  try {
    const results=await runJuryChecks(result=>{
      const row=document.createElement("li");
      const title=document.createElement("strong");
      title.textContent=result.title+" — "+(result.passed?"Conforme esperado":"Divergência");
      row.dataset.passed=String(result.passed);
      const expected=document.createElement("p");
      expected.textContent="Esperado: "+result.expected;
      const observed=document.createElement("p");
      observed.textContent="Observado: "+result.observed;
      row.append(title,expected,observed);
      list.append(row);
    });
    status.textContent=results.filter(r=>r.passed).length+" de "+results.length+" ensaios conformes com os resultados esperados.";
  } catch {
    status.textContent="Não foi possível concluir os ensaios neste navegador.";
  } finally { button.disabled=false; }
});
