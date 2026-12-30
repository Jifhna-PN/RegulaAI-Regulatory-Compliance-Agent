from fastapi import FastAPI
from . import models  # noqa: F401
from .database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="RegulaAI API", version="0.1.0")


@app.get("/")
def root():
    return {"message": "RegulaAI backend is running!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}
