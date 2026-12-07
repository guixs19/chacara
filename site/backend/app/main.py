import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import admins_do_env
from app.database import Base, SessionLocal, engine
from app.models import Usuario
from app.routes import auth, visitantes, reservas
# from app.routes import admin  # quando criar

logger = logging.getLogger("chacara")
logging.basicConfig(level=logging.INFO)

# ---------- Cria tabelas ----------
Base.metadata.create_all(bind=engine)


# ---------- Espelha os ADMs do .env no banco ----------
def sincronizar_admins():
    """Garante que os 3 ADMs do .env existam no banco com role=admin."""
    db = SessionLocal()
    try:
        for adm in admins_do_env():
            u = db.query(Usuario).filter(Usuario.email == adm["email"]).first()
            if u is None:
                db.add(Usuario(
                    nome=adm["nome"],
                    email=adm["email"],
                    senha_hash=adm["senha_hash"],
                    role="admin",
                ))
                logger.info("ADM criado: %s (%s)", adm["nome"], adm["email"])
            else:
                u.nome = adm["nome"]
                u.senha_hash = adm["senha_hash"]
                u.role = "admin"
                logger.info("ADM sincronizado: %s (%s)", adm["nome"], adm["email"])
        db.commit()
    finally:
        db.close()


sincronizar_admins()

# ---------- App ----------
app = FastAPI(
    title="API Chácara Pandora",
    version="1.0.0",
    description="Back-end do sistema da Chácara Pandora",
    contact={"name": "Chácara Pandora"},
    # Em produção:
    # docs_url=None, redoc_url=None, openapi_url=None,
)

# ---------- CORS ----------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Headers de segurança ----------
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data: https:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response


# ---------- API ----------
app.include_router(auth.router, prefix="/api")
app.include_router(visitantes.router, prefix="/api")
app.include_router(reservas.router, prefix="/api")
# app.include_router(admin.router, prefix="/api")


@app.get("/api/health", tags=["Health"])
def health():
    return {"ok": True, "servico": "Chacara Pandora API", "versao": "1.0.0"}


# ---------- Front-end ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
FRONT_DIR = os.path.join(SITE_DIR, "frontend")

logger.info("FRONT_DIR = %s (existe=%s)", FRONT_DIR, os.path.isdir(FRONT_DIR))

if not os.path.isdir(FRONT_DIR):
    raise RuntimeError(
        f"Diretório do front não encontrado: {FRONT_DIR}. "
        "Confira a estrutura site/frontend."
    )

# Monta CSS/JS do front (img opcional)
for sub in ("css", "js"):
    d = os.path.join(FRONT_DIR, sub)
    if os.path.isdir(d):
        app.mount(f"/{sub}", StaticFiles(directory=d), name=sub)
    else:
        logger.warning("Pasta estática ausente: %s", d)

# HTMLs do front (só os que existem hoje)
HTMLS = (
    "index.html",
    "chacara.html",
    "admin.html",
    # "login.html",     # login está no index.html (abas)
    # "registro.html",  # registro está no index.html (abas)
    # "painel.html",    # criar quando fizer o painel do usuário
    # "visita.html",    # criar quando fizer o form de lead
)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(FRONT_DIR, "index.html"))


for _nome in HTMLS:
    _path = os.path.join(FRONT_DIR, _nome)
    if not os.path.isfile(_path):
        logger.warning("HTML ausente: %s", _path)
        continue

    def _make(nome=_nome):
        def _handler():
            return FileResponse(os.path.join(FRONT_DIR, nome))
        return _handler

    app.add_api_route(
        f"/{_nome}",
        _make(),
        methods=["GET"],
        include_in_schema=False,
    )