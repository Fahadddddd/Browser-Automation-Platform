import asyncio

from fastapi import APIRouter, WebSocket, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .schemas import CreateJobRequest
from .models import Job
from .database import get_db
from .queue_manager import job_queue, semaphore
from .automation import run_job
from .websocket_manager import manager

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

router = APIRouter()


@router.post("/jobs")
async def create_job(
    payload: CreateJobRequest,
    db: AsyncSession = Depends(get_db)
):
    job = Job(
        url=payload.url,
        goal=payload.goal,
        status="PENDING"
    )

    db.add(job)

    await db.commit()

    await db.refresh(job)

    await job_queue.put(job.id)

    return {
        "job_id": str(job.id)
    }


@router.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    await manager.connect(job_id, websocket)

    try:
        while True:
            await websocket.receive_text()

    except:
        manager.disconnect(job_id)


async def worker(db_factory):
    while True:
        job_id = await job_queue.get()

        async with semaphore:
            async for db in db_factory():
                result = None

                try:
                    query = select(Job).where(Job.id == job_id)

                    res = await db.execute(query)

                    job = res.scalar_one()

                    job.status = "RUNNING"

                    await db.commit()

                    await asyncio.sleep(3)

                    result = await run_job(
                        str(job.id),
                        job.url,
                        job.goal
                    )

                    

                    if result["status"] == "COMPLETED":

                        job.status = "COMPLETED"

                        job.result = result["result"]

                        job.logs = result["logs"]

                        job.screenshot_path = result["screenshot_path"]

                    else:

                        job.status = "FAILED"

                        job.error = result.get("error")

                        job.logs = result["logs"]

                    await db.commit()

                except Exception as e:
                    print(e)

        job_queue.task_done()

@router.get("/jobs/{job_id}")
async def get_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )

    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return job