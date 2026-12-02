from fastapi import FastAPI
app = FastAPI(title="THERMA tile-server scaffold")
@app.get("/health")
def health():
    return {"status": "up", "service": "tile-server", "mode": "scaffold", "functional_ready": False}
