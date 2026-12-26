from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.storage import backend_name, init_db
from app.routers.auth import router as auth_router
from app.routers.realtime import router as realtime_router

settings = get_settings()
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,  # required for cookie auth
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
    await init_db()
    print(f"Familychat using database backend: {backend_name()}")


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "database": backend_name()}


app.include_router(auth_router)
app.include_router(realtime_router)
