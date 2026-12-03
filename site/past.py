from pathlib import Path

BASE = Path("site-chacara")

estrutura = {
    "frontend/src/components": [],
    "frontend/src/pages": [],
    "frontend/src/assets": [],
    "frontend/src/styles": [],
    "frontend/src/services": [],
    "frontend/public": [],
    "frontend": ["src/App.jsx", "src/main.jsx", "package.json", "index.html"],
    "backend/src/controllers": [],
    "backend/src/models": [],
    "backend/src/routes": [],
    "backend/src/middlewares": [],
    "backend/src/config": [],
    "backend/src/services": [],
    "backend/src/utils": [],
    "backend": ["src/server.js", "package.json", ".env", ".env.example"],
    "docs": [],
}

print("=" * 40)
print("   CRIANDO PROJETO CHACARA")
print("=" * 40)

for pasta, arquivos in estrutura.items():
    (BASE / pasta).mkdir(parents=True, exist_ok=True)
    print(f"[OK] Pasta: {pasta}")
    for arq in arquivos:
        caminho = BASE / pasta / arq
        caminho.touch(exist_ok=True)
        print(f"     Arquivo: {pasta}/{arq}")

(BASE / "README.md").write_text(
    "# Projeto Chacara\n\n## Estrutura\n- frontend/\n- backend/\n- docs/\n",
    encoding="utf-8",
)
(BASE / ".gitignore").write_text(
    "node_modules/\n.env\ndist/\nbuild/\n*.log\n",
    encoding="utf-8",
)

print("\n" + "=" * 40)
print("   PROJETO CRIADO COM SUCESSO!")
print("=" * 40)
print(f"\nLocal: {BASE.resolve()}")