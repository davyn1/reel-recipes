from fastapi import FastAPI

from app.api import imports, recipes, review

app = FastAPI(title="reel-recipes")
app.include_router(recipes.router)
app.include_router(review.router)
app.include_router(imports.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
