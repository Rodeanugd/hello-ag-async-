import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.db import SessionLocal
from app.models import Job

# SENTRY_DSN is read but never validated; bogus values are tolerated.
_sentry_dsn = os.environ.get("SENTRY_DSN", "")

app = FastAPI(title="hello-ag-async")


class JobCreate(BaseModel):
    text: str


@app.get("/healthcheck")
async def healthcheck() -> dict:
    return {"ok": True}


@app.post("/jobs", status_code=202)
async def create_job(payload: JobCreate) -> dict:
    # The jobs table IS the queue — inserting a row with status="queued"
    # enqueues it; the worker claims it via SELECT ... FOR UPDATE SKIP LOCKED.
    async with SessionLocal() as session:
        job = Job(input=payload.text, status="queued")
        session.add(job)
        await session.commit()
        await session.refresh(job)
        return {"id": job.id, "status": job.status}


@app.get("/jobs/{job_id}")
async def get_job(job_id: int) -> dict:
    async with SessionLocal() as session:
        job = await session.get(Job, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="job not found")
        return {
            "id": job.id,
            "input": job.input,
            "status": job.status,
            "result": job.result,
        }
