from fastapi import FastAPI

app = FastAPI(title="reel-recipes")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
