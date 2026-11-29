from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app.config import settings
from app.routers import auth, items, me, reviews


def _operation_id(route: APIRoute) -> str:
    # Stable, readable operation ids for generated clients (e.g. "create_item").
    return route.name


def create_app() -> FastAPI:
    app = FastAPI(title="memreps API", version="0.1.0", generate_unique_id_function=_operation_id)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for router in (auth.router, me.router, items.router, reviews.router):
        app.include_router(router)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
