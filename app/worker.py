"""Background worker: claims queued jobs from Postgres (the jobs table is the
queue), processes them, writes results back. Runs as a separate App Platform
worker component sharing the same image as the web service.

Uses SELECT ... FOR UPDATE SKIP LOCKED so multiple worker instances could run
concurrently without grabbing the same job — the standard DB-backed queue
pattern (no Redis needed).
"""
import asyncio
from datetime import datetime

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Job

_POLL_INTERVAL_SECONDS = 2


async def _process_next() -> bool:
    """Claim and process one queued job. Returns True if a job was handled."""
    async with SessionLocal() as session:
        stmt = (
            select(Job)
            .where(Job.status == "queued")
            .order_by(Job.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        job = (await session.execute(stmt)).scalar_one_or_none()
        if job is None:
            return False

        # Claim it: mark processing + commit (releases the row lock).
        job.status = "processing"
        await session.commit()

        # Simulate work so the async transition is observable in the demo.
        await asyncio.sleep(2)

        job.result = f"processed: {job.input.upper()} (len={len(job.input)})"
        job.status = "done"
        job.updated_at = datetime.utcnow()
        await session.commit()
        print(f"job {job.id} done", flush=True)
        return True


async def main() -> None:
    print("hello-ag-async worker started; polling for jobs...", flush=True)
    while True:
        try:
            handled = await _process_next()
        except Exception as exc:
            print(f"worker error: {exc!r}", flush=True)
            handled = False
        if not handled:
            await asyncio.sleep(_POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
