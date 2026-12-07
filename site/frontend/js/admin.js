// =====================================================
// ADMIN — só ADM entra. XSS-safe (sem innerHTML).
// Depende de: api.js, auth.js
// =====================================================

const adm = exigirAdm(); // redireciona se não for adm
if (!adm) throw new Error("Acesso negado");

renderTexto(document.getElementById("saudacao"), `ADM: ${adm.nome}`);
document.getElementById("btnSair").addEventListener("click", logout);

// ---------- helpers de tabela (DOM puro) ----------
function tabela(headers, linhas, renderLinha) {
  const table = criarEl("table");
  const thead = criarEl("thead");
  const trHead = criarEl("tr");
  headers.forEach((h) => trHead.appendChild(criarEl("th", {}, h)));
  thead.appendChild(trHead);
  table.appendChild(thead);

  const tbody = criarEl("tbody");
  if (linhas.length === 0) {
    const tr = criarEl("tr");
    const td = criarEl("td", { colSpan: headers.length, class: "vazio" }, "Nenhum registro.");
    tr.appendChild(td);
    tbody.appendChild(tr);
  } else {
    linhas.forEach((item) => tbody.appendChild(renderLinha(item)));
  }
  table.appendChild(tbody);
  return table;
}

// =====================================================
// USUÁRIOS
// =====================================================
let usuariosCache = [];

async function carregarUsuarios() {
  const box = document.getElementById("tabelaUsuarios");
  const msg = document.getElementById("msgUsuarios");
  renderTexto(msg, "Carregando...");
  msg.className = "msg";

  try {
    usuariosCache = await api.get("/admin/usuarios");
    renderTexto(msg, "");

    limparEl(box);
    box.appendChild(
      tabela(
        ["ID", "Nome", "E-mail", "Papel", "Ação"],
        usuariosCache,
        (u) => {
          const tr = criarEl("tr");
          tr.appendChild(criarEl("td", {}, String(u.id)));
          tr.appendChild(criarEl("td", {}, u.nome));
          tr.appendChild(criarEl("td", {}, u.email));

          const ehAdmin = u.role === "admin";   // ← corrigido
          const tdRole = criarEl("td");
          tdRole.appendChild(
            criarEl("span",
              { class: ehAdmin ? "tag tag-adm" : "tag tag-user" },
              ehAdmin ? "ADM" : "Usuário")       // ← corrigido
          );
          tr.appendChild(tdRole);

          const tdAcao = criarEl("td");
          const btn = criarEl("button", { class: "btn-del", type: "button" }, "Remover");
          btn.addEventListener("click", () => removerUsuario(u));
          tdAcao.appendChild(btn);
          tr.appendChild(tdAcao);

          return tr;
        }
      )
    );
    atualizarSelectUsuarios();
  } catch (err) {
    msg.className = "msg erro";
    renderTexto(msg, err.message);
  }
}

async function removerUsuario(u) {
  if (!confirm(`Remover o usuário "${u.nome}"? Isso apaga as reservas dele.`)) return;
  const msg = document.getElementById("msgUsuarios");
  try {
    await api.del(`/admin/usuarios/${u.id}`);
    renderTexto(msg, "");
    await carregarUsuarios();
    await carregarReservas();
  } catch (err) {
    msg.className = "msg erro";
    renderTexto(msg, err.message);
  }
}

function atualizarSelectUsuarios() {
  const sel = document.getElementById("usuarioId");
  limparEl(sel);

  if (usuariosCache.length === 0) {
    sel.appendChild(criarEl("option", { value: "" }, "Nenhum usuário cadastrado"));
    sel.disabled = true;
    return;
  }

  sel.disabled = false;
  sel.appendChild(criarEl("option", { value: "" }, "Selecione um usuário"));
  usuariosCache.forEach((u) => {
    sel.appendChild(criarEl("option", { value: String(u.id) }, `${u.nome} (${u.email})`));
  });
}

// =====================================================
// RESERVAS
// =====================================================
async function carregarReservas() {
  const box = document.getElementById("tabelaReservas");
  const msg = document.getElementById("msgReserva");
  renderTexto(msg, "Carregando...");
  msg.className = "msg";

  try {
    const reservas = await api.get("/admin/reservas");
    renderTexto(msg, "");

    const nomePorId = Object.fromEntries(usuariosCache.map((u) => [u.id, u.nome]));

    limparEl(box);
    box.appendChild(
      tabela(
        ["ID", "Usuário", "Entrada", "Saída", "Hóspedes", "Total", "Status", "Ação"],
        reservas,
        (r) => {
          const tr = criarEl("tr");
          tr.appendChild(criarEl("td", {}, String(r.id)));
          tr.appendChild(criarEl("td", {}, nomePorId[r.usuario_id] || `#${r.usuario_id}`));
          tr.appendChild(criarEl("td", {}, fmtData(r.data_entrada)));
          tr.appendChild(criarEl("td", {}, fmtData(r.data_saida)));
          tr.appendChild(criarEl("td", {}, String(r.num_hospedes)));
          tr.appendChild(criarEl("td", {},
            `R$ ${Number(r.valor_total).toLocaleString("pt-BR", { minimumFractionDigits: 2 })}`));
          tr.appendChild(criarEl("td", {}, r.status));

          const tdAcao = criarEl("td");
          const btn = criarEl("button", { class: "btn-del", type: "button" }, "Remover");
          btn.addEventListener("click", () => removerReserva(r));
          tdAcao.appendChild(btn);
          tr.appendChild(tdAcao);

          return tr;
        }
      )
    );
  } catch (err) {
    msg.className = "msg erro";
    renderTexto(msg, err.message);
  }
}

async function removerReserva(r) {
  if (!confirm(`Remover a reserva #${r.id}?`)) return;
  const msg = document.getElementById("msgReserva");
  try {
    await api.del(`/admin/reservas/${r.id}`);
    renderTexto(msg, "");
    await carregarReservas();
  } catch (err) {
    msg.className = "msg erro";
    renderTexto(msg, err.message);
  }
}

// ---------- criar reserva ----------
document.getElementById("formReserva").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("msgReserva");
  renderTexto(msg, "");
  msg.className = "msg";

  const usuarioId = document.getElementById("usuarioId").value;
  const dataEntrada = document.getElementById("dataEntrada").value;
  const dataSaida = document.getElementById("dataSaida").value;
  const numHospedes = parseInt(document.getElementById("numHospedes").value, 10);
  const observacoes = document.getElementById("observacoes").value.trim();

  if (!usuarioId) return exibirErro(msg, "Selecione um usuário.");
  if (!dataEntrada || !dataSaida) return exibirErro(msg, "Informe entrada e saída.");
  if (dataSaida <= dataEntrada) return exibirErro(msg, "Saída deve ser depois da entrada.");
  if (!Number.isInteger(numHospedes) || numHospedes < 1) return exibirErro(msg, "Hóspedes inválido.");

  try {
    await api.post("/admin/reservas", {
      usuario_id: parseInt(usuarioId, 10),
      data_entrada: dataEntrada,
      data_saida: dataSaida,
      num_hospedes: numHospedes,
      observacoes: observacoes || null,
    });
    msg.className = "msg ok";
    renderTexto(msg, "Reserva adicionada!");
    document.getElementById("formReserva").reset();
    await carregarReservas();
  } catch (err) {
    exibirErro(msg, err.message);
  }
});

function exibirErro(el, texto) {
  el.className = "msg erro";
  renderTexto(el, texto);
}

// ---------- init ----------
(async function init() {
  await carregarUsuarios();
  await carregarReservas();
})();