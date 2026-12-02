from fastapi import FastAPI
app = FastAPI(title="THERMA science-worker scaffold")
@app.get("/health")
def health():
    return {"status": "up", "service": "science-worker", "mode": "scaffold", "functional_ready": False}
