from fastapi import FastAPI

app = FastAPI(title="RegulaAI API", version="0.1.0")


@app.get("/")
def root():
    return {"message": "RegulaAI backend is running!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}
