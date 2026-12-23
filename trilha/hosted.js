"use strict";
const field = id => document.getElementById(id);
field("access").addEventListener("submit", async event => {
  event.preventDefault();
  field("result").hidden = true;
  field("token").value = "";
  const chave = field("key").value;
  field("key").value = "";
  field("message").textContent = "Solicitando acesso…";
  try {
    const response = await fetch("/lab/sessao", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({chave, org: field("org").value, perfil: field("role").value})
    });
    if (!response.ok) throw new Error("Acesso indisponível");
    const result = await response.json();
    field("token").value = result.token;
    field("result").hidden = false;
    field("message").textContent = "Token emitido. Válido por 15 minutos.";
  } catch {
    field("message").textContent = "Acesso não autorizado ou serviço indisponível.";
  }
});
