
from uuid import uuid4
from threading import Lock

from fastapi import BackgroundTasks, FastAPI, HTTPException

from src.ingestion.pipeline import ingest_documents

app = FastAPI(title="Week 5 Enterprise RAG Assessment")

tasks = {}
tasks_lock = Lock()


def run_ingestion(task_id: str):
    with tasks_lock:
        tasks[task_id]["status"] = "running"

    try:
        chunks = ingest_documents()

        with tasks_lock:
            tasks[task_id]["status"] = "completed"
            tasks[task_id]["result"] = {
                "chunks_processed": len(chunks)
            }

    except Exception as exc:
        with tasks_lock:
            tasks[task_id]["status"] = "failed"
            tasks[task_id]["error"] = str(exc)


@app.get("/")
def home():
    return {"message": "Enterprise RAG API is running"}


@app.post("/ingest", status_code=202)
def start_ingestion(background_tasks: BackgroundTasks):
    task_id = str(uuid4())

    with tasks_lock:
        tasks[task_id] = {"status": "queued"}

    background_tasks.add_task(run_ingestion, task_id)

    return {
        "task_id": task_id,
        "status": "queued"
    }


@app.get("/ingest/{task_id}")
def get_ingestion_status(task_id: str):
    with tasks_lock:
        task = tasks.get(task_id)

        if task is None:
            raise HTTPException(
                status_code=404,
                detail="Task not found"
            )

        return {"task_id": task_id, **task}
