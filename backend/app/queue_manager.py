import asyncio

job_queue = asyncio.Queue()

MAX_CONCURRENT_JOBS = 2

semaphore = asyncio.Semaphore(MAX_CONCURRENT_JOBS)