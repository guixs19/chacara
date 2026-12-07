// =====================================================
// INDEX — abas, login, registro e animação suave
// Depende de: api.js, auth.js
// =====================================================

// ---------- Elementos ----------
const abaIndicador = document.getElementById("abaIndicador");
const abas = document.querySelectorAll(".aba");
const painelLogin = document.getElementById("formLogin");
const painelRegistro = document.getElementById("formRegistro");

// ---------- Animação entre abas ----------
function trocarAba(alvo) {
  const ehLogin = alvo === "login";

  // Move o indicador deslizante
  abaIndicador.classList.toggle("direita", !ehLogin);

  // Atualiza estado visual + acessibilidade
  abas.forEach((b) => {
    const ativa = b.dataset.aba === alvo;
    b.classList.toggle("ativa", ativa);
    b.setAttribute("aria-selected", ativa ? "true" : "false");
  });

  // Limpa mensagens
  renderTexto(document.getElementById("erro-login"), "");
  renderTexto(document.getElementById("erro-registro"), "");
  document.getElementById("erro-login").classList.remove("msg-ok");
  document.getElementById("erro-registro").classList.remove("msg-ok");

  const painelAtual = ehLogin ? painelRegistro : painelLogin;
  const painelNovo = ehLogin ? painelLogin : painelRegistro;

  // Se o painel atual está visível, faz fade-out antes de trocar
  if (painelAtual.classList.contains("ativo")) {
    painelAtual.classList.add("saindo-esquerda");
    setTimeout(() => {
      painelAtual.classList.remove("ativo", "saindo-esquerda");
      painelNovo.classList.add("ativo");
    }, 180); // combina com a duração do fadeOutEsquerda
  } else {
    painelNovo.classList.add("ativo");
  }
}

abas.forEach((btn) => {
  btn.addEventListener("click", () => trocarAba(btn.dataset.aba));
});

// ---------- LOGIN (fluxo normal) ----------
painelLogin.addEventListener("submit", async (e) => {
  e.preventDefault();
  const erroEl = document.getElementById("erro-login");
  const btn = document.getElementById("btnEntrar");
  renderTexto(erroEl, "");
  erroEl.classList.remove("msg-ok");

  const email = document.getElementById("login-email").value.trim();
  const senha = document.getElementById("login-senha").value;

  if (!validarEmail(email)) return renderTexto(erroEl, "E-mail inválido.");
  if (!validarSenha(senha)) return renderTexto(erroEl, "Senha deve ter 8+ caracteres.");

  btn.disabled = true;
  const original = btn.textContent;
  btn.textContent = "Entrando...";

  try {
    const usuario = await login(email, senha); // sem chave_adm
    renderTexto(erroEl, `Bem-vindo, ${usuario.nome}!`);
    erroEl.classList.add("msg-ok");

    // Detecção de ADM pelo role retornado do backend
    setTimeout(() => {
      window.location.href =
        usuario.role === "admin" ? "admin.html" : "chacara.html";
    }, 400);
  } catch (err) {
    renderTexto(erroEl, err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = original;
  }
});

// ---------- REGISTRO ----------
painelRegistro.addEventListener("submit", async (e) => {
  e.preventDefault();
  const erroEl = document.getElementById("erro-registro");
  const btn = document.getElementById("btnRegistrar");
  renderTexto(erroEl, "");
  erroEl.classList.remove("msg-ok");

  const nome = document.getElementById("reg-nome").value.trim();
  const email = document.getElementById("reg-email").value.trim();
  const senha = document.getElementById("reg-senha").value;

  if (nome.length < 3) return renderTexto(erroEl, "Nome deve ter pelo menos 3 caracteres.");
  if (!validarEmail(email)) return renderTexto(erroEl, "E-mail inválido.");
  if (!validarSenha(senha)) return renderTexto(erroEl, "Senha deve ter 8+ caracteres.");

  btn.disabled = true;
  const original = btn.textContent;
  btn.textContent = "Criando...";

  try {
    await registrar(nome, email, senha);
    window.location.href = "chacara.html";
  } catch (err) {
    renderTexto(erroEl, err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = original;
  }
});

// ---------- Já logado? Redireciona ----------
(function redirecionarSeLogado() {
  const u = getUsuario();
  const token = getAccess();
  if (!u || !token) return;

  window.location.href =
    u.role === "admin" ? "admin.html" : "chacara.html";
})();