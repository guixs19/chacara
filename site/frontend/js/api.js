// =====================================================
// API — fetch central, Bearer, refresh automático
// Depende de: auth.js (para salvarSessao/limparSessao)
// =====================================================

// O backend registra tudo sob /api (main.py: include_router(..., prefix="/api"))
const API_BASE = "http://localhost:8000/api";

// Chaves de storage centralizadas
const STORAGE = {
  access: "chacara_access",
  refresh: "chacara_refresh",
  usuario: "chacara_usuario",
};

let _refreshEmAndamento = null; // evita múltiplos refresh simultâneos

// ---------- storage ----------
function getAccess() {
  return localStorage.getItem(STORAGE.access);
}
function getRefresh() {
  return localStorage.getItem(STORAGE.refresh);
}
function getUsuario() {
  const raw = localStorage.getItem(STORAGE.usuario);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}
function salvarSessao(data) {
  // data = { usuario, token, refresh_token }
  localStorage.setItem(STORAGE.access, data.token);
  localStorage.setItem(STORAGE.refresh, data.refresh_token);
  localStorage.setItem(STORAGE.usuario, JSON.stringify(data.usuario));
}
function limparSessao() {
  localStorage.removeItem(STORAGE.access);
  localStorage.removeItem(STORAGE.refresh);
  localStorage.removeItem(STORAGE.usuario);
}

// ---------- refresh ----------
async function renovarTokens() {
  const refresh_token = getRefresh();
  if (!refresh_token) throw new Error("Sem refresh token");

  const res = await fetch(`${API_BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token }),
  });

  if (!res.ok) {
    limparSessao();
    throw new Error("Sessão expirada");
  }

  const data = await res.json(); // { usuario, token, refresh_token }
  salvarSessao(data);
  return data.token;
}

// ---------- fetch principal ----------
/**
 * apiFetch(path, options)
 * - Adiciona Authorization automaticamente
 * - Se receber 401, tenta refresh 1x e repete a request
 * - Lança Error com .status e .detail
 */
async function apiFetch(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };

  const access = getAccess();
  if (access) headers["Authorization"] = `Bearer ${access}`;

  let res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  // Access expirado → tenta refresh e repete UMA vez
  if (res.status === 401 && getRefresh()) {
    try {
      if (!_refreshEmAndamento) {
        _refreshEmAndamento = renovarTokens().finally(() => {
          _refreshEmAndamento = null;
        });
      }
      const novoAccess = await _refreshEmAndamento;

      headers["Authorization"] = `Bearer ${novoAccess}`;
      res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    } catch {
      limparSessao();
      window.location.href = "index.html";   // ← corrigido
      throw new Error("Sessão expirada");
    }
  }

  if (!res.ok) {
    let detail = "Erro na requisição";
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch { /* resposta sem JSON */ }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }

  // 204 / sem corpo
  if (res.status === 204) return null;
  return res.json();
}

// ---------- atalhos ----------
const api = {
  get: (path) => apiFetch(path),
  post: (path, body) =>
    apiFetch(path, { method: "POST", body: JSON.stringify(body) }),
  put: (path, body) =>
    apiFetch(path, { method: "PUT", body: JSON.stringify(body) }),
  del: (path) => apiFetch(path, { method: "DELETE" }),
};