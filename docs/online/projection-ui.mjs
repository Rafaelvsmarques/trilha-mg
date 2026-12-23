import { calculateProjection } from "./projection.mjs";
import { PRICES } from "./engine.mjs";

const el = id => document.getElementById(id);
const fields = ["projection-budget", "projection-count", "projection-share"].map(el);
const money = micros => new Intl.NumberFormat("pt-BR", {style:"currency",currency:"BRL"}).format(micros / 1000000);
const number = value => new Intl.NumberFormat("pt-BR").format(value);
const percent = value => new Intl.NumberFormat("pt-BR",{maximumFractionDigits:1}).format(value) + "%";

function refresh() {
  const status = el("projection-status");
  try {
    if (fields.some(f => f.value === "" || !f.validity.valid)) throw new RangeError("Campos inválidos");
    const [budget, count, share] = fields.map(f => f.valueAsNumber);
    const result = calculateProjection(Math.round(budget * 100), count, share);
    el("projection-used").textContent = money(result.costMicros);
    el("projection-available").textContent = money(result.remainingMicros);
    el("projection-utilization").textContent = result.utilization === null ? "Não aplicável" : percent(result.utilization);
    el("projection-breakdown").textContent = number(result.svmCount) + " SVM × " + money(PRICES.svm) + " + " + number(result.logisticCount) + " regressão logística × " + money(PRICES.logistica) + ".";
    status.dataset.level = result.remainingMicros < 0 || result.threshold >= 90 ? "high" : "normal";
    status.textContent = result.remainingMicros < 0 ? "Projeção acima do orçamento; revise o volume ou o mix antes de executar." :
      result.threshold === null ? "Orçamento zero: percentual não aplicável." :
      result.threshold === 100 ? "Projeção atinge o teto de orçamento." :
      result.threshold ? "Faixa de atenção: " + result.threshold + "% atingidos." : "Projeção abaixo do primeiro patamar de atenção (50%).";
  } catch {
    for (const id of ["projection-used","projection-available","projection-utilization"]) el(id).textContent = "—";
    el("projection-breakdown").textContent = "";
    status.dataset.level = "high";
    status.textContent = "Informe orçamento de R$ 0 a R$ 1.000.000, volume inteiro de 0 a 1.000.000 e percentual inteiro de 0 a 100.";
  }
}
fields.forEach(field => field.addEventListener("input", refresh));
refresh();
