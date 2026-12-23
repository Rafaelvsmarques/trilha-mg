"use strict";
const el = (id) => document.getElementById(id);
let token = "",
  panel,
  pending,
  key;
async function api(path, method = "GET", body, headers = {}) {
  const res = await fetch((path.startsWith("v2/") ? "/" : "/v1/") + path, {
    method,
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
      ...headers,
    },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok && !data.id) throw Error(data.detail + " (" + res.status + ")");
  return data;
}
function run(fn) {
  return async (e) => {
    e.preventDefault();
    const button = e.submitter || e.currentTarget;
    button.disabled = true;
    el("notice").textContent = "";
    try {
      await fn();
    } catch (err) {
      el("notice").textContent = err.message;
    } finally {
      button.disabled = false;
    }
  };
}
function item(id, text, buttons = {}) {
  const row = document.createElement("div");
  row.className = "item";
  row.textContent = text + "\n";
  for (const [label, fn] of Object.entries(buttons)) {
    const b = document.createElement("button");
    b.textContent = label;
    b.onclick = run(fn);
    row.append(b);
  }
  el(id).append(row);
}
const money = (n) =>
  (n / 1e6).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
    maximumFractionDigits: 6,
  });
async function refresh() {
  panel = await api("painel");
  const r = panel.perfil;
  el("portal").hidden = false;
  el("login").hidden = true;
  for (const role of ["operador", "revisor", "gestor", "auditor"]) el(role).hidden = role !== r;
  const titles = {operador:"Central de decisões", revisor:"Fila de revisão", gestor:"Gestão e FinOps", auditor:"Auditoria e evidências"};
  el("page-title").textContent = titles[r];
  el("budget-value").textContent = money(panel.cap);
  el("spent-value").textContent = money(panel.consumo);
  el("available-value").textContent = money(Math.max(0, panel.cap - panel.consumo));
  el("model-value").textContent = panel.rotas.length;
  const percent = panel.cap ? Math.round(100 * panel.consumo / panel.cap) : 0;
  el("budget-meter").value = Math.min(percent,100);
  el("budget-percent").textContent = percent + "%";
  el("budget-status").textContent = panel.alerta ? "Alerta de " + panel.alerta + "%" : "Dentro do limite";
  el("finops").hidden = !["gestor", "auditor"].includes(r);
  el("scope-form").hidden = r !== "gestor";
  el("binding-form").hidden = r !== "gestor";
  el("identity").textContent =
    (panel.demo ? "Laboratório • " : "") + "Órgão " + panel.org + " / " + r;
  el("balance").textContent =
    "Disponível " +
    money(panel.cap - panel.consumo) +
    " de " +
    money(panel.cap) +
    " • Política v" +
    panel.version +
    (panel.alerta ? " • Alerta " + panel.alerta + "%" : "");
  const selected = el("route").value;
  el("route").replaceChildren(
    ...(panel.rotas.some(d => ["svm","logistica"].includes(d.name)) ? [new Option("Auto • rota local econômica", "auto")] : []),
    ...panel.rotas.map((d) => new Option(d.name + " • " + d.region, d.name)),
  );
  if ([...el("route").options].some((option) => option.value === selected))
    el("route").value = selected;
  if (r === "revisor") {
    el("queue").textContent = "";
    const jobs = await api("fila");
    if (!jobs.length) el("queue").textContent = "Fila vazia.";
    for (const j of jobs) {
      const decide = async (decisao, motivo) => {
        await api("revisoes", "POST", {
          pedido: j.id,
          revisao: j.revision,
          politica: panel.version,
          decisao,
          motivo,
        });
        await refresh();
      };
      item(
        "queue",
        j.id +
          " • " +
          j.reason +
          " • " +
          (j.reviewer ? "atribuído • " : "") +
          (j.ref || "sem referência"),
        {
          Assumir: async () => {
            await api("consultas/" + j.id + "/assumir", "POST");
            await refresh();
          },
          ...(j.ref
            ? { "Usar catálogo": () => decide("orientar", "validado") }
            : {}),
          Encaminhar: () => decide("encaminhar", "sem_base"),
          Recusar: () => decide("recusar", "privacidade"),
        },
      );
    }
  }
  if (r === "gestor") {
    el("cap").max = panel.ceiling;
    el("cap").value = panel.cap;
    el("models").value = panel.rotas.map((d) => d.name).join(",");
    el("members").textContent = "";
    const members = await api("vinculos");
    const selectedUser = el("binding-user").value;
    el("binding-user").replaceChildren(...members.filter(m => m.role === "operador" && m.active).map(m => new Option(m.user,m.user)));
    if ([...el("binding-user").options].some(o => o.value === selectedUser)) el("binding-user").value = selectedUser;
    el("groups-user").replaceChildren(...members.filter(m => m.role === "operador" && m.active).map(m => new Option(m.user,m.user)));
    for (const m of members) {
      const update = async (action) => {
        await api("vinculos/" + m.user + "/" + action, "PUT");
        await refresh();
      };
      item(
        "members",
        m.role +
          " • " +
          m.user +
          (m.active
            ? m.pendente
              ? " • pendente"
              : " • ativo"
            : " • revogado"),
        m.active && m.role !== "gestor"
          ? {
              Confirmar: () => update("confirmar"),
              Revogar: () => update("revogar"),
            }
          : {},
      );
    }
  }
  if (["gestor", "auditor"].includes(r)) {
    el("finance").hidden = false;
    const budget = await api("finops");
    el("scope-list").replaceChildren();
    if (!budget.cotas.length) el("scope-list").textContent = "Nenhuma cota complementar definida.";
    for (const quota of budget.cotas) {
      item("scope-list", quota.dimension + " · " + quota.scope + "\n" + money(quota.consumo) + " de " + money(quota.cap) + " · saldo " + money(quota.saldo));
    }
    el("bill").textContent = "";
    for (const f of await api("faturas/" + panel.mes))
      item(
        "bill",
        f.id +
          " • " +
          f.route +
          " • " +
          f.status +
          " • " +
          money(f.cost) +
          " • reservado " +
          money(f.hold),
      );
  }
  el("finance").hidden = !["gestor", "auditor"].includes(r);
  el("finops-v2").hidden = !["gestor", "auditor"].includes(r);
  el("unit-form").hidden = r !== "gestor";
  el("groups-form").hidden = r !== "gestor";
  if (["gestor", "auditor"].includes(r)) {
    const data = await api("v2/finops");
    el("unit-list").replaceChildren();
    if (!data.cotas.length && !data.grupos.length) el("unit-list").textContent = "Nenhum limite de unidade ou grupo adicional.";
    for (const q of data.cotas) item("unit-list", q.dimension + " · " + q.scope + " · " + q.unit + ": " + q.consumo + " / " + q.cap);
    for (const g of data.grupos) item("unit-list", g.actor + " · grupo " + g.scope);
  }
  el("agent-draft").hidden = r !== "gestor";
  el("agent-run").hidden = r !== "operador";
  const versions = await api("v2/agentes");
  el("agent-list").replaceChildren();
  if (!versions.length) el("agent-list").textContent = "Nenhum agente disponível.";
  for (const v of versions) {
    const actions = {};
    const current = v.policy === panel.version;
    const latest = Math.max(...versions.filter(a => a.id === v.id).map(a => a.version)) === v.version;
    if (r === "revisor" && v.status === "rascunho" && current && latest) actions.Aprovar = async () => {
      await api("v2/agentes/" + v.id + "/" + v.version + "/aprovar", "PUT"); await refresh();
    };
    if (r === "gestor" && v.status !== "revogado") actions.Revogar = async () => {
      await api("v2/agentes/" + v.id + "/" + v.version + "/revogar", "PUT"); await refresh();
    };
    if (r === "gestor") actions["Criar nova versão"] = async () => {
      el("agent-id").value = v.id; el("agent-prev").value = Math.max(...versions.filter(a => a.id === v.id).map(a => a.version));
      el("agent-name").value = v.name; el("agent-tool").value = v.tool; el("agent-name").focus();
    };
    const status = !current && v.status !== "revogado" ? v.status + " · política desatualizada; " + (r === "gestor" ? "crie nova versão" : "solicite nova versão ao gestor") : v.status;
    item("agent-list", v.name + " · v" + v.version + " · " + status + " · " + v.tool, actions);
  }
  const selectedAgent = el("agent-select").value;
  el("agent-select").replaceChildren(...versions.filter(v => v.status === "aprovado" && v.policy === panel.version).map(v => new Option(v.name + " v" + v.version, v.id + "/" + v.version)));
  if ([...el("agent-select").options].some(o => o.value === selectedAgent)) el("agent-select").value = selectedAgent;
}
el("login").onsubmit = run(async () => {
  token = el("token").value.trim();
  el("token").value = "";
  await refresh();
});
el("exit").onclick = () => location.reload();
el("refresh").onclick = run(refresh);
function display(j) {
  el("code").value = j.id;
  el("result").textContent = [
    j.status + " • " + j.reason,
    j.answer,
    j.ref ? "Base sintética v1 / " + j.ref : "",
    "Débito " + money(j.cost) + " • Reserva " + money(j.hold),
  ]
    .filter(Boolean)
    .join("\n");
  el("appeal").hidden = !["rascunho", "concluido", "bloqueado"].includes(
    j.status,
  );
}
el("request").onsubmit = run(async () => {
  const body = {
    rota: el("route").value,
    texto: el("text").value,
    finalidade: "atendimento",
  };
  if (!body.rota) throw Error("Nenhum modelo autorizado.");
  if (pending !== JSON.stringify(body)) {
    pending = JSON.stringify(body);
    key = crypto.randomUUID();
  }
  display(await api(body.rota === "auto" ? "v2/gateway/consultas" : "consultas", "POST", body, { "Idempotency-Key": key }));
  pending = null;
  await refresh();
});
el("lookup").onsubmit = run(async () =>
  display(await api("consultas/" + encodeURIComponent(el("code").value))),
);
el("appeal").onclick = run(async () =>
  display(
    await api(
      "consultas/" + encodeURIComponent(el("code").value) + "/contestar",
      "POST",
    ),
  ),
);
el("policy").onsubmit = run(async () => {
  await api("v2/politica", "PUT", {
    limite: Number(el("cap").value),
    versao: panel.version,
    habilitar: el("models")
      .value.split(",")
      .map((v) => v.trim())
      .filter(Boolean),
  });
  await refresh();
});
el("download").onclick = run(async () => {
  const end = Math.floor(Date.now() / 1000);
  let after = 0;
  do {
    const data = await api(
      "eventos?inicio=" + (end - 86400) + "&fim=" + end + "&apos=" + after,
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(data)], { type: "application/json" }),
    );
    a.download = "auditoria-" + after + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    after = data.eventos.length === 200 ? data.eventos.at(-1).id : 0;
  } while (after);
});

el("scope-form").onsubmit = run(async () => {
  await api("finops/cotas", "PUT", {dimension: el("scope-dimension").value,
    scope: el("scope-code").value, cap: Number(el("scope-cap").value)});
  await refresh();
  el("notice").textContent = "Cota salva.";
});
el("binding-form").onsubmit = run(async () => {
  const dimensions = ["contrato", "centro_custo", "projeto", "grupo", "aplicacao"];
  await api("finops/vinculos/" + encodeURIComponent(el("binding-user").value), "PUT",
    Object.fromEntries(dimensions.map(d => [d, el(d).value])));
  await refresh();
  el("notice").textContent = "Vínculo salvo.";
});

el("scope-export").onclick = run(async () => {
  let after = "", records = [];
  do {
    const data = await api("finops/extrato?mes=" + encodeURIComponent(panel.mes) + "&apos=" + encodeURIComponent(after));
    records.push(...data.registros);
    after = data.proximo;
  } while (after);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify({org: panel.org, mes: panel.mes, moeda: "BRL", unidade: "microrreal", registros: records}, null, 2)], {type:"application/json"}));
  a.download = "finops-" + panel.mes + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
  el("notice").textContent = "Extrato preparado para download.";
});

el("unit-form").onsubmit = run(async () => {
  await api("v2/finops/cotas", "PUT", {dimensao:el("unit-dimension").value, escopo:el("unit-scope").value,
    unidade:el("unit-type").value, limite:Number(el("unit-cap").value)});
  await refresh();
  el("notice").textContent = "Limite salvo.";
});
el("groups-form").onsubmit = run(async () => {
  await api("v2/finops/grupos/" + encodeURIComponent(el("groups-user").value), "PUT",
    {grupos:el("groups-values").value.split(",").map(v=>v.trim()).filter(Boolean)});
  await refresh();
  el("notice").textContent = "Grupos salvos.";
});
el("attempt-export").onclick = run(async () => {
  let cursor = "", org = null;
  const mes = panel.mes, records = [], pages = [], seen = new Set();
  do {
    const data = await api("v2/finops/tentativas?mes=" + encodeURIComponent(mes) + "&apos=" + encodeURIComponent(cursor));
    if (data.apos !== cursor || data.mes !== mes || data.moeda !== "BRL" ||
        (org !== null && data.org !== org) || !data.assinatura_hmac)
      throw Error("Extrato divergente; repita a exportação.");
    org = data.org;
    pages.push(data);
    records.push(...data.tentativas);
    cursor = data.proximo;
    if (cursor && seen.has(cursor)) throw Error("Cursor repetido.");
    seen.add(cursor);
  } while (cursor);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify({org, mes, moeda:"BRL", tentativas:records, paginas:pages}, null, 2)], {type:"application/json"}));
  a.download = "tentativas-" + mes + ".json"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
  el("notice").textContent = "Recibos preparados para download.";
});
el("agent-draft").onsubmit = run(async () => {
  const id = el("agent-id").value.trim() || crypto.randomUUID();
  const data = await api("v2/agentes/" + encodeURIComponent(id), "PUT", {versao_anterior:Number(el("agent-prev").value),
    nome:el("agent-name").value, ferramenta:el("agent-tool").value});
  el("agent-id").value = data.id; el("agent-prev").value = data.versao; await refresh();
  el("notice").textContent = "Rascunho aguardando aprovação do revisor.";
});
el("agent-run").onsubmit = run(async () => {
  const value = el("agent-select").value;
  if (!value) throw Error("Nenhum agente aprovado.");
  const data = await api("v2/agentes/" + value + "/executar", "POST", {consulta:el("agent-query").value});
  el("agent-output").textContent = [data.status,...data.resultados.map(d => [d.ref || d.id, d.texto || d.excerpt].join(" · "))].join("\n");
});
