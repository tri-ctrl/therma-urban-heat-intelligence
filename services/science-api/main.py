from fastapi import FastAPI
app = FastAPI(title="THERMA science-api scaffold")
@app.get("/health")
def health():
    return {"status": "up", "service": "science-api", "mode": "scaffold", "functional_ready": False}
