"""Background processing infrastructure.

Provides a pluggable job execution model that can run in-process (for development)
or be swapped for Celery/ARQ/RQ in production. The Telegram webhook never blocks
while processing audio — jobs are dispatched to background workers immediately.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


# ─── Job Definition ──────────────────────────────────────────────────────────


class BackgroundJobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BackgroundJob:
    """Represents a unit of background work."""

    job_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    status: BackgroundJobStatus = BackgroundJobStatus.PENDING
    priority: int = 0  # Higher = processed first
    max_retries: int = 3
    retry_count: int = 0
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None
    error: str | None = None
    result: Any = None

    @property
    def duration_ms(self) -> float | None:
        if self.started_at is None:
            return None
        end = self.completed_at or time.time()
        return (end - self.started_at) * 1000

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "name": self.name,
            "status": self.status.value,
            "priority": self.priority,
            "retry_count": self.retry_count,
            "duration_ms": self.duration_ms,
            "error": self.error,
        }


# ─── Task Function Type ─────────────────────────────────────────────────────

# A task function receives the job payload dict and returns a result
TaskFunc = Callable[[dict[str, Any]], Awaitable[Any]]


# ─── Queue Interface ─────────────────────────────────────────────────────────


class JobQueue:
    """Abstract job queue interface.

    Swap this implementation for Celery/ARQ/RQ by providing an alternative
    class that implements enqueue(), dequeue(), and size().
    """

    async def enqueue(self, job: BackgroundJob) -> None:
        """Add a job to the queue."""
        raise NotImplementedError

    async def dequeue(self) -> BackgroundJob | None:
        """Remove and return the highest-priority job, or None."""
        raise NotImplementedError

    async def size(self) -> int:
        """Return the number of pending jobs."""
        raise NotImplementedError

    async def cancel(self, job_id: str) -> bool:
        """Cancel a pending job. Returns True if cancelled."""
        raise NotImplementedError

    def supports_concurrency(self) -> bool:
        """Whether this queue supports concurrent workers."""
        return False


# ─── In-Memory Queue (Development) ──────────────────────────────────────────


class InMemoryJobQueue(JobQueue):
    """In-memory priority queue for development and single-process use."""

    def __init__(self) -> None:
        self._jobs: dict[str, BackgroundJob] = {}
        self._order: list[str] = []

    async def enqueue(self, job: BackgroundJob) -> None:
        self._jobs[job.job_id] = job
        # Insert maintaining priority order (highest priority first)
        inserted = False
        for i, jid in enumerate(self._order):
            if self._jobs[jid].priority < job.priority:
                self._order.insert(i, jid)
                inserted = True
                break
        if not inserted:
            self._order.append(job.job_id)
        logger.debug("Job enqueued: %s (priority=%d)", job.name, job.priority)

    async def dequeue(self) -> BackgroundJob | None:
        while self._order:
            jid = self._order.pop(0)
            job = self._jobs.pop(jid, None)
            if job and job.status == BackgroundJobStatus.PENDING:
                return job
        return None

    async def size(self) -> int:
        return sum(
            1 for jid in self._order if jid in self._jobs
            and self._jobs[jid].status == BackgroundJobStatus.PENDING
        )

    async def cancel(self, job_id: str) -> bool:
        if job_id in self._jobs and self._jobs[job_id].status == BackgroundJobStatus.PENDING:
            self._jobs[job_id].status = BackgroundJobStatus.CANCELLED
            return True
        return False

    def supports_concurrency(self) -> bool:
        return False


# ─── Worker ──────────────────────────────────────────────────────────────────


class BackgroundWorker:
    """Executes jobs from a queue using registered task functions.

    The worker polls the queue at a configurable interval and executes
    matching tasks. Supports graceful shutdown, concurrency limits,
    and automatic retry on failure.
    """

    def __init__(
        self,
        queue: JobQueue,
        concurrency: int = 4,
        poll_interval: float = 0.5,
    ) -> None:
        self._queue = queue
        self._tasks: dict[str, TaskFunc] = {}
        self._concurrency = concurrency
        self._poll_interval = poll_interval
        self._running = False
        self._active_tasks: int = 0
        self._semaphore: asyncio.Semaphore | None = None
        self._worker_task: asyncio.Task | None = None

    def register(self, task_name: str, func: TaskFunc) -> None:
        """Register a task function by name."""
        self._tasks[task_name] = func
        logger.debug("Registered task: %s", task_name)

    async def start(self) -> None:
        """Start the worker polling loop."""
        if self._running:
            return
        self._running = True
        self._semaphore = asyncio.Semaphore(self._concurrency)
        self._worker_task = asyncio.create_task(self._run_loop())
        logger.info(
            "Worker started (concurrency=%d, tasks=%s)",
            self._concurrency,
            list(self._tasks.keys()),
        )

    async def stop(self) -> None:
        """Stop the worker gracefully, waiting for active tasks to finish."""
        self._running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        # Wait for active tasks
        while self._active_tasks > 0:
            await asyncio.sleep(0.1)
        logger.info("Worker stopped")

    async def _run_loop(self) -> None:
        """Main worker loop: dequeue jobs and execute them."""
        while self._running:
            try:
                if self._semaphore is None:
                    break

                job = await self._queue.dequeue()
                if job is None:
                    await asyncio.sleep(self._poll_interval)
                    continue

                if job.name not in self._tasks:
                    logger.error("No task registered for: %s", job.name)
                    job.status = BackgroundJobStatus.FAILED
                    job.error = f"No task registered for: {job.name}"
                    continue

                # Execute with concurrency limit
                await self._semaphore.acquire()
                self._active_tasks += 1
                asyncio.create_task(self._execute_job(job))

            except asyncio.CancelledError:
                break
            except Exception:
                logger.error("Worker loop error", exc_info=True)
                await asyncio.sleep(1.0)

    async def _execute_job(self, job: BackgroundJob) -> None:
        """Execute a single job with retry logic."""
        task_func = self._tasks[job.name]
        try:
            job.status = BackgroundJobStatus.RUNNING
            job.started_at = time.time()
            logger.info("Executing job: %s (%s)", job.name, job.job_id)

            result = await asyncio.wait_for(
                task_func(job.payload),
                timeout=120.0,  # 2 minute hard timeout per job
            )
            job.status = BackgroundJobStatus.COMPLETED
            job.result = result
            job.completed_at = time.time()
            logger.info(
                "Job completed: %s (%s) in %.1fms",
                job.name,
                job.job_id,
                job.duration_ms or 0,
            )

        except asyncio.TimeoutError:
            job.retry_count += 1
            if job.retry_count < job.max_retries:
                job.status = BackgroundJobStatus.PENDING
                job.error = f"Timeout on attempt {job.retry_count}"
                logger.warning(
                    "Job timed out, retrying: %s (%s, attempt %d/%d)",
                    job.name,
                    job.job_id,
                    job.retry_count,
                    job.max_retries,
                )
                await self._queue.enqueue(job)
            else:
                job.status = BackgroundJobStatus.FAILED
                job.error = "Max retries exceeded (timeout)"
                job.completed_at = time.time()
                logger.error(
                    "Job failed after max retries: %s (%s)",
                    job.name,
                    job.job_id,
                )

        except Exception as e:
            job.retry_count += 1
            if job.retry_count < job.max_retries:
                job.status = BackgroundJobStatus.PENDING
                job.error = str(e)
                logger.warning(
                    "Job failed, retrying: %s (%s, attempt %d/%d): %s",
                    job.name,
                    job.job_id,
                    job.retry_count,
                    job.max_retries,
                    str(e),
                )
                await self._queue.enqueue(job)
            else:
                job.status = BackgroundJobStatus.FAILED
                job.error = str(e)
                job.completed_at = time.time()
                logger.error(
                    "Job failed after max retries: %s (%s): %s",
                    job.name,
                    job.job_id,
                    str(e),
                )

        finally:
            self._active_tasks -= 1
            self._semaphore.release()  # type: ignore[union-attr]


# ─── Job Dispatcher ──────────────────────────────────────────────────────────


class JobDispatcher:
    """High-level interface for dispatching background jobs.

    The webhook handler calls dispatch() to immediately return 200 to Telegram
    while the actual processing happens in the background.
    """

    def __init__(self, queue: JobQueue) -> None:
        self._queue = queue

    async def dispatch(
        self,
        task_name: str,
        payload: dict[str, Any],
        *,
        priority: int = 0,
        max_retries: int = 3,
        job_id: str | None = None,
    ) -> BackgroundJob:
        """Dispatch a background job."""
        job = BackgroundJob(
            name=task_name,
            payload=payload,
            priority=priority,
            max_retries=max_retries,
        )
        if job_id:
            job.job_id = job_id
        await self._queue.enqueue(job)
        logger.info(
            "Dispatched job: %s (id=%s, priority=%d)",
            task_name,
            job.job_id,
            priority,
        )
        return job


# ─── Singleton ───────────────────────────────────────────────────────────────

_queue: JobQueue | None = None
_worker: BackgroundWorker | None = None
_dispatcher: JobDispatcher | None = None


def get_queue() -> JobQueue:
    global _queue
    if _queue is None:
        _queue = InMemoryJobQueue()
    return _queue


def get_worker() -> BackgroundWorker:
    global _worker
    if _worker is None:
        _worker = BackgroundWorker(queue=get_queue(), concurrency=4)
    return _worker


def get_dispatcher() -> JobDispatcher:
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = JobDispatcher(queue=get_queue())
    return _dispatcher


def register_task(task_name: str, func: TaskFunc) -> None:
    """Register a task function with the global worker."""
    get_worker().register(task_name, func)
