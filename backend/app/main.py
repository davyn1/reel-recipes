from fastapi import FastAPI

from app.api import recipes

app = FastAPI(title="reel-recipes")
app.include_router(recipes.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
