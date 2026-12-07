// =====================================================
// AUTH — sessão, guardas de rota e helpers XSS-safe
// (depende de api.js carregado antes)
// =====================================================

// ---------- login / registro / logout ----------
async function login(email, senha, chaveAdm = null) {
  const body = { email, senha };
  if (chaveAdm) body.chave_adm = chaveAdm;

  const data = await api.post("/auth/login", body);
  salvarSessao(data);
  return data.usuario;
}

async function registrar(nome, email, senha) {
  const data = await api.post("/auth/registro", { nome, email, senha });
  salvarSessao(data);
  return data.usuario;
}

function logout() {
  limparSessao();
  window.location.href = "login.html";
}

// ---------- guardas de rota ----------
function exigirLogin() {
  if (!getAccess()) {
    window.location.href = "login.html";
    return null;
  }
  return getUsuario();
}

function exigirAdm() {
  const u = exigirLogin();
  if (!u) return null;
  if (u.role !== "adm") {
    window.location.href = "index.html";
    return null;
  }
  return u;
}

// ---------- helpers XSS-safe para DOM ----------
/**
 * criarEl(tag, props, ...filhos)
 * - Sempre usa textContent para strings → imune a XSS
 * - Nunca aceita innerHTML
 */
function criarEl(tag, props = {}, ...filhos) {
  const el = document.createElement(tag);

  for (const [k, v] of Object.entries(props)) {
    if (k === "class") el.className = v;
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (k.startsWith("on") && typeof v === "function") {
      el.addEventListener(k.slice(2).toLowerCase(), v);
    } else if (k in el) {
      el[k] = v;
    } else {
      el.setAttribute(k, v);
    }
  }

  for (const f of filhos) {
    if (f == null) continue;
    el.appendChild(typeof f === "string" ? document.createTextNode(f) : f);
  }
  return el;
}

/**
 * escapeHtml(s) — só use se REALMENTE precisar montar string HTML.
 * Prefira criarEl. Este helper escapa os 5 caracteres perigosos.
 */
function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/**
 * renderTexto(elDestino, texto) — escreve texto puro (sem HTML)
 */
function renderTexto(elDestino, texto) {
  elDestino.textContent = texto;
}

/**
 * limparEl(el) — remove todos os filhos de forma segura
 */
function limparEl(el) {
  while (el.firstChild) el.removeChild(el.firstChild);
}

// ---------- validação básica no client ----------
function validarEmail(email) {
  // Mesma ideia do EmailStr, simplificada
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function validarSenha(senha) {
  return typeof senha === "string" && senha.length >= 8;
}