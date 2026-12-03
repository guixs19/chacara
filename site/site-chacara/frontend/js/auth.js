// ============================================================
// auth.js — Funções de autenticação e cadastro
// ============================================================

async function cadastrarVisitante({ nome, telefone, email }) {
  const resp = await API.post('/visitantes/', { nome, telefone, email });
  const dados = await resp.json();

  if (!resp.ok) throw new Error(_extrairErro(dados));

  localStorage.setItem('visitante', JSON.stringify(dados.visitante));
  localStorage.setItem('clienteNome', dados.visitante.nome);
  return dados;
}

async function login({ email, senha }) {
  const resp = await API.post('/auth/login', { email, senha });
  const dados = await resp.json();
  if (!resp.ok) throw new Error(dados.detail || 'Erro ao fazer login');
  TokenStorage.salvar(dados);
  localStorage.setItem('usuario', JSON.stringify(dados.usuario));
  return dados;
}

async function registrar({ nome, email, senha }) {
  const resp = await API.post('/auth/registro', { nome, email, senha });
  const dados = await resp.json();
  if (!resp.ok) throw new Error(dados.detail || 'Erro ao registrar');
  TokenStorage.salvar(dados);
  localStorage.setItem('usuario', JSON.stringify(dados.usuario));
  return dados;
}

function logout() {
  TokenStorage.limpar();
  window.location.href = 'index.html';
}

function exigirLogin() {
  if (!TokenStorage.estaLogado()) window.location.href = 'index.html';
}

function usuarioAtual() {
  const u = localStorage.getItem('usuario');
  return u ? JSON.parse(u) : null;
}

function _extrairErro(dados) {
  if (dados.detail) {
    if (Array.isArray(dados.detail)) {
      return dados.detail.map(e => `${e.loc?.slice(1).join('.')}: ${e.msg}`).join('\n');
    }
    return dados.detail;
  }
  return 'Erro desconhecido';
}

window.Auth = { cadastrarVisitante, login, registrar, logout, exigirLogin, usuarioAtual };