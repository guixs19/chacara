from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.database import Base, engine
from app.routes import auth, visitantes, reservas

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API Chácara Pandora",
    version="1.0.0",
    description="Back-end do sistema da Chácara Pandora",
    contact={"name": "Chácara Pandora"},
)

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

app.include_router(auth.router, prefix="/api")
app.include_router(visitantes.router, prefix="/api")
app.include_router(reservas.router, prefix="/api")

@app.get("/api/health", tags=["Health"])
def health():
    return {"ok": True, "servico": "Chacara Pandora API", "versao": "1.0.0"}

# =====================================================
# SERVING DO FRONT-END
# =====================================================
# main.py está em: site/backend/app/main.py
# FRONT aponta para: site/site-chacara/frontend
FRONT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "site-chacara", "frontend")
)
JS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "site-chacara", "frontend", "js")
)

print("FRONT =", FRONT)
print("Existe?", os.path.isdir(FRONT))
print("Conteudo:", os.listdir(FRONT) if os.path.isdir(FRONT) else "N/A")
print("JS_DIR =", JS_DIR)
print("Existe?", os.path.isdir(JS_DIR))
print("Conteudo:", os.listdir(JS_DIR) if os.path.isdir(JS_DIR) else "N/A")

os.makedirs(JS_DIR, exist_ok=True)
app.mount("/js", StaticFiles(directory=JS_DIR), name="js")

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(FRONT, "index.html"))

@app.get("/chacara.html", include_in_schema=False)
def chacara():
    return FileResponse(os.path.join(FRONT, "chacara.html"))