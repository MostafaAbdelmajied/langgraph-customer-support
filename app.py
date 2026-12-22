from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
import uvicorn

from database import Base, engine
from graph import graph
import models


app = FastAPI()
FRONTEND_FILE = Path(__file__).resolve().parent / "frontend" / "index.html"


@app.on_event("startup")
def startup():
    # Create the tickets table if it does not exist yet.
    Base.metadata.create_all(bind=engine)


@app.get("/")
def home():
    # Serve the simple chat page.
    return FileResponse(FRONTEND_FILE)


@app.post("/chat")
def chat(payload: dict):
    # Read the user query from the request body.
    query = payload.get("query", "").strip()

    if not query:
        return {"response": "Please send a valid query."}

    # Run the LangGraph flow: retrieval, supervisor, then answer or escalation.
    result = graph.invoke({"query": query})
    return {"response": result["response"]}


if __name__ == "__main__":
    # Run the FastAPI app with Uvicorn.
    uvicorn.run(app, host="127.0.0.1", port=8000)
