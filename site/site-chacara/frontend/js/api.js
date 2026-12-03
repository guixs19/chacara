// ============================================================
// api.js — Cliente HTTP com auto-refresh de token
// ============================================================

const API_URL = 'http://localhost:3000/api';

const TokenStorage = {
  getAccess()  { return localStorage.getItem('access_token'); },
  getRefresh() { return localStorage.getItem('refresh_token'); },

  salvar({ access_token, refresh_token }) {
    if (access_token)  localStorage.setItem('access_token', access_token);
    if (refresh_token) localStorage.setItem('refresh_token', refresh_token);
  },

  limpar() {
    ['access_token', 'refresh_token', 'usuario'].forEach(k => localStorage.removeItem(k));
  },

  estaLogado() { return !!this.getAccess(); },
};

let refreshEmAndamento = null;

async function renovarToken() {
  if (refreshEmAndamento) return refreshEmAndamento;

  const refresh = TokenStorage.getRefresh();
  if (!refresh) throw new Error('Sem refresh token');

  refreshEmAndamento = (async () => {
    try {
      const resp = await fetch(`${API_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (!resp.ok) throw new Error('Refresh inválido');
      const dados = await resp.json();
      TokenStorage.salvar(dados);
      return dados.access_token;
    } finally {
      refreshEmAndamento = null;
    }
  })();

  return refreshEmAndamento;
}

async function request(path, options = {}, tentarDeNovo = true) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const token = TokenStorage.getAccess();
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const resp = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (resp.status === 401 && tentarDeNovo && TokenStorage.getRefresh()) {
    try {
      const novoToken = await renovarToken();
      headers['Authorization'] = `Bearer ${novoToken}`;
      return fetch(`${API_URL}${path}`, { ...options, headers });
    } catch {
      TokenStorage.limpar();
      throw new Error('Sessão expirada');
    }
  }

  return resp;
}

const API = {
  get:    (p)    => request(p, { method: 'GET' }),
  post:   (p, b) => request(p, { method: 'POST',   body: JSON.stringify(b) }),
  put:    (p, b) => request(p, { method: 'PUT',    body: JSON.stringify(b) }),
  patch:  (p, b) => request(p, { method: 'PATCH',  body: JSON.stringify(b) }),
  delete: (p)    => request(p, { method: 'DELETE' }),
};

window.API = API;
window.TokenStorage = TokenStorage;