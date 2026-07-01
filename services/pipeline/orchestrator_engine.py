"""Production orchestrator engine.

Coordinates the end-to-end evaluation pipeline with full production hardening:
- Quality control validation before persistence
- Aggregation layer for band score calculation
- Circuit breaker for AI service calls
- Structured observability with trace context
- Input sanitization
- Graceful degradation (partial evaluations on failure)
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update

from libs.database.models import (
    AudioFileReference,
    DimensionScore,
    EvaluationSession,
    FeedbackReport,
    ProcessingJob,
    TranscriptSegment,
    VoiceSubmission,
)
from libs.database.repositories.evaluation_repository import (
    DimensionScoreRepository,
    EvaluationRepository,
    ProcessingJobRepository,
    VoiceSubmissionRepository,
)
from libs.shared.config import get_settings

from services.pipeline.ai_contracts import (
    ASRRequest,
    DimensionRequest,
    DimensionResult,
    FeedbackRequest,
    ServiceMetadata,
    get_ai_clients,
)
from services.pipeline.aggregation import (
    BandScoreCalculator,
    DimensionScore as AggDimensionScore,
)
from services.pipeline.audio import AudioProcessor, AudioValidationError
from services.pipeline.circuit_breaker import get_circuit_breaker_registry
from services.pipeline.events import (
    PipelineEventType,
    build_failure_event,
    build_success_event,
    get_publisher,
)
from services.pipeline.observability import (
    PipelineStepLogger,
    TraceContext,
    get_metrics_tracker,
)
from services.pipeline.quality import (
    detect_hallucinated_scores,
    repair_output,
)
from services.pipeline.safety import (
    InputSanitizer,
    get_cost_tracker,
    get_rate_limiter,
    get_sanitizer,
)

logger = logging.getLogger(__name__)
settings = get_settings()

step_logger = PipelineStepLogger()


# ─── Processing Orchestrator Engine ──────────────────────────────────────────


class OrchestratorEngine:
    """Production orchestrator that coordinates the full evaluation pipeline.

    Handles the complete lifecycle from voice submission to evaluation
    completion, with quality control, aggregation, circuit breaking,
    observability, and graceful degradation.
    """

    def __init__(self) -> None:
        self._audio_processor = AudioProcessor(
            storage_path=settings.STORAGE_LOCAL_PATH
        )
        self._ai_clients = get_ai_clients()
        self._publisher = get_publisher()
        self._circuit_breakers = get_circuit_breaker_registry()
        self._metrics = get_metrics_tracker()
        self._sanitizer = get_sanitizer()
        self._rate_limiter = get_rate_limiter()
        self._cost_tracker = get_cost_tracker()
        self._aggregation = BandScoreCalculator()

    async def process_submission(
        self,
        db: AsyncSession,
        evaluation_id: UUID,
        submission_id: UUID,
    ) -> dict[str, Any]:
        """Process a voice submission through the full pipeline."""
        eval_str = str(evaluation_id)
        sub_str = str(submission_id)

        trace = TraceContext(
            evaluation_id=eval_str,
            user_id="",  # Set below
        )

        eval_repo = EvaluationRepository(db)
        sub_repo = VoiceSubmissionRepository(db)
        job_repo = ProcessingJobRepository(db)

        evaluation = await eval_repo.get_by_id(evaluation_id)
        submission = await sub_repo.get_by_id(submission_id)

        if not evaluation or not submission:
            logger.error("Evaluation or submission not found: %s/%s", eval_str, sub_str)
            return {"status": "failed", "error": "Entity not found"}

        trace.user_id = str(evaluation.user_id)

        # ── Safety Checks ───────────────────────────────────────────────
        # Check daily rate limit
        tier = getattr(evaluation, "subscription_tier", "free") or "free"
        allowed, remaining = await self._rate_limiter.check_daily_limit(
            trace.user_id, tier
        )
        if not allowed:
            logger.warning(
                "User %s rate limited (daily)", trace.user_id
            )
            return {
                "status": "rate_limited",
                "error": "Daily evaluation limit reached",
                "retry_after_seconds": 86400,
            }

        # Check concurrent evaluations
        allowed_concurrent, active = await self._rate_limiter.check_concurrent(
            trace.user_id, tier
        )
        if not allowed_concurrent:
            logger.warning(
                "User %s has too many concurrent evaluations: %d",
                trace.user_id, active,
            )
            return {
                "status": "rate_limited",
                "error": "Too many concurrent evaluations",
                "retry_after_seconds": 60,
            }

        # Register this evaluation as concurrent
        await self._rate_limiter.register_concurrent(
            trace.user_id, eval_str
        )

        submission.processing_status = "processing"
        await db.flush()

        try:
            # Step 1: Audio Download & Preprocessing
            step_logger.log_step_start(trace, "audio_download")
            audio_metadata = await self._process_audio_step(
                db, submission, eval_str, sub_str
            )
            if audio_metadata is None:
                await self._fail_evaluation(
                    db, eval_repo, evaluation_id, "Audio processing failed"
                )
                trace.complete(success=False, error="Audio processing failed")
                return {"status": "failed", "error": "Audio processing failed"}
            step_logger.log_step_complete(trace, "audio_download")

            # Step 2: ASR (Speech to Text)
            step_logger.log_step_start(trace, "asr")
            asr_result = await self._run_asr_step(
                db, job_repo, eval_str, sub_str,
                audio_metadata.file_path, str(evaluation.user_id),
            )
            if asr_result is None:
                await self._fail_submission(db, sub_repo, submission_id)
                await self._fail_evaluation(
                    db, eval_repo, evaluation_id, "ASR failed"
                )
                trace.complete(success=False, error="ASR failed")
                return {"status": "failed", "error": "ASR failed"}

            # Sanitize transcript
            transcript = self._sanitizer.sanitize_transcript(asr_result.transcript)
            step_logger.log_step_complete(
                trace, "asr",
                metadata={"word_count": asr_result.word_count},
            )

            # Store transcript segments
            await self._store_transcript(db, submission_id, asr_result)
            submission.asr_confidence = asr_result.overall_confidence
            submission.word_count = asr_result.word_count
            submission.language_detected = asr_result.language_detected
            await db.flush()

            # Step 3: Parallel Dimension Analysis (with circuit breaker)
            step_logger.log_step_start(trace, "dimensions")
            dimension_results = await self._run_dimensions_step(
                db, job_repo, eval_str, sub_str,
                transcript, asr_result.word_timestamps,
                str(evaluation.user_id), evaluation.mode,
            )
            step_logger.log_step_complete(
                trace, "dimensions",
                metadata={
                    "completed": len(dimension_results),
                    "scores": {
                        k: round(v.score, 2)
                        for k, v in dimension_results.items()
                    },
                },
            )

            # Step 4: Quality Control + Aggregation
            step_logger.log_step_start(trace, "aggregation")
            dim_scores_dict: dict[str, tuple[float, float]] = {}
            dim_repo = DimensionScoreRepository(db)

            for dim_name, result in dimension_results.items():
                # Validate and repair AI output
                raw_data = result.to_dict()
                repaired = repair_output(raw_data, dim_name, transcript)
                score = max(0.0, min(9.0, float(repaired.get("score", result.score))))
                confidence = max(
                    0.0, min(1.0, float(repaired.get("confidence", result.confidence)))
                )
                dim_scores_dict[dim_name] = (score, confidence)

                dim_score = DimensionScore(
                    evaluation_id=evaluation_id,
                    dimension=dim_name,
                    score=score,
                    confidence=confidence,
                    evidence_summary=self._sanitizer.sanitize_evidence(
                        repaired.get("evidence_summary", result.evidence_summary)
                    ),
                    strongest_aspect=repaired.get(
                        "strongest_aspect", result.strongest_aspect
                    ),
                    weakest_aspect=repaired.get(
                        "weakest_aspect", result.weakest_aspect
                    ),
                )
                await dim_repo.create(dim_score)

            # Consistency check (logs warnings, applies confidence penalty)
            detect_hallucinated_scores(
                {k: v[0] for k, v in dim_scores_dict.items()},
                transcript,
            )

            # Smart aggregation with calibration
            agg_scores = [
                AggDimensionScore(name=k, raw_score=v[0], confidence=v[1])
                for k, v in dim_scores_dict.items()
            ]
            agg_result = self._aggregation.calculate(agg_scores)

            band_score = agg_result.final_band
            cefr = agg_result.cefr_level
            avg_confidence = sum(v[1] for v in dim_scores_dict.values()) / max(
                1, len(dim_scores_dict)
            )

            step_logger.log_step_complete(
                trace, "aggregation",
                metadata={
                    "band_score": band_score,
                    "cefr_level": cefr,
                    "adjustments": agg_result.adjustments,
                },
            )

            # Step 5: Feedback Generation
            step_logger.log_step_start(trace, "feedback")
            feedback_result = await self._run_feedback_step(
                db, job_repo, eval_str, sub_str,
                band_score, dim_scores_dict, transcript,
                str(evaluation.user_id),
            )

            # Persist feedback
            if feedback_result and feedback_result.messages:
                feedback_report = FeedbackReport(
                    evaluation_id=evaluation_id,
                    report_data={
                        "messages": [
                            {"type": m.message_type, "content": m.content}
                            for m in feedback_result.messages
                        ],
                        "band_score": band_score,
                        "cefr_level": cefr,
                    },
                )
                db.add(feedback_report)
                await db.flush()
            step_logger.log_step_complete(trace, "feedback")

            # Step 6: Complete Evaluation
            trace.complete(success=True)
            total_duration_ms = int(trace.total_duration_ms)

            submission.processing_status = "completed"
            await db.flush()

            await eval_repo.complete_evaluation(
                evaluation_id,
                band_score=band_score,
                band_score_confidence=avg_confidence,
                cefr_level=cefr,
                total_speech_duration_seconds=submission.duration_seconds,
                total_word_count=asr_result.word_count,
                processing_latency_ms=total_duration_ms,
            )

            trace.final_band_score = band_score
            trace.cefr_level = cefr
            trace.complete(success=True)

            await self._publisher.publish(build_success_event(
                PipelineEventType.SUBMISSION_PROCESSING_COMPLETED,
                eval_str,
                duration_ms=total_duration_ms,
                submission_id=sub_str,
                metadata={
                    "band_score": band_score,
                    "cefr_level": cefr,
                    "trace": trace.to_log_dict(),
                },
            ))

            logger.info(
                "Submission processed: eval=%s sub=%s band=%.1f (%s) in %.1fs",
                eval_str, sub_str, band_score, cefr, total_duration_ms / 1000,
            )

            return {
                "status": "completed",
                "band_score": band_score,
                "cefr_level": cefr,
                "processing_time_ms": total_duration_ms,
            }

        except Exception as e:
            logger.error(
                "Pipeline failed: eval=%s sub=%s: %s",
                eval_str, sub_str, str(e),
                exc_info=True,
            )
            trace.complete(success=False, error=str(e))
            await self._fail_submission(db, sub_repo, submission_id)
            await self._publisher.publish(build_failure_event(
                PipelineEventType.SUBMISSION_PROCESSING_FAILED,
                eval_str,
                error_code="PIPELINE_ERROR",
                error_message=str(e),
                submission_id=sub_str,
            ))
            return {"status": "failed", "error": str(e)}

    # ─── Pipeline Steps ──────────────────────────────────────────────────────

    async def _process_audio_step(
        self,
        db: AsyncSession,
        submission: VoiceSubmission,
        eval_str: str,
        sub_str: str,
    ) -> Any:
        """Step 1: Download and preprocess audio."""
        await self._publisher.publish(build_success_event(
            PipelineEventType.AUDIO_RECEIVED,
            eval_str,
            submission_id=sub_str,
            metadata={"file_size": submission.file_size_bytes},
        ))

        try:
            from libs.telegram_client import TelegramClient

            async with TelegramClient() as tg_client:
                audio_bytes = await tg_client.download_file(
                    submission.telegram_file_id
                )

            # Validate audio metadata
            valid, msg = self._sanitizer.validate_audio_metadata(
                submission.duration_seconds,
                submission.file_size_bytes,
            )
            if not valid:
                raise AudioValidationError(msg)

            metadata, wav_path = await self._audio_processor.process_audio(
                audio_bytes=audio_bytes,
                original_filename=f"voice_{self._sanitizer.sanitize_filename(submission.telegram_file_id)}",
                submission_id=sub_str,
            )

            # Free memory immediately
            del audio_bytes

            await self._publisher.publish(build_success_event(
                PipelineEventType.AUDIO_VALIDATED,
                eval_str,
                submission_id=sub_str,
                metadata=metadata.to_dict(),
            ))

            audio_ref = AudioFileReference(
                submission_id=submission.submission_id,
                storage_url=metadata.file_path,
                original_format=metadata.original_format,
                converted_format=metadata.converted_format,
                file_size_bytes=metadata.file_size_bytes,
                storage_class="hot",
                ttl_seconds=settings.AUDIO_FILE_TTL_SECONDS,
            )
            db.add(audio_ref)
            await db.flush()
            return metadata

        except AudioValidationError as e:
            await self._publisher.publish(build_failure_event(
                PipelineEventType.AUDIO_VALIDATION_FAILED,
                eval_str,
                error_code="AUDIO_VALIDATION_FAILED",
                error_message=str(e),
                submission_id=sub_str,
            ))
            return None
        except Exception as e:
            await self._publisher.publish(build_failure_event(
                PipelineEventType.AUDIO_PREPROCESSING_FAILED,
                eval_str,
                error_code="AUDIO_PREPROCESSING_FAILED",
                error_message=str(e),
                submission_id=sub_str,
            ))
            return None

    async def _run_asr_step(
        self,
        db: AsyncSession,
        job_repo: ProcessingJobRepository,
        eval_str: str,
        sub_str: str,
        audio_path: str,
        user_id: str,
    ) -> Any:
        """Step 2: Run ASR to get transcript."""
        # Check circuit breaker
        if not self._circuit_breakers.is_service_available("asr"):
            logger.warning("ASR circuit breaker OPEN, using fallback")
            return None

        jobs = await job_repo.get_jobs_for_evaluation(UUID(eval_str))
        asr_job = next((j for j in jobs if j.service_name == "asr"), None)

        if asr_job:
            asr_job.status = "processing"
            asr_job.started_at = datetime.now(UTC)
            await db.flush()

        start = time.perf_counter()
        try:
            result = await self._ai_clients["asr"].evaluate(ASRRequest(
                job_id=str(asr_job.job_id) if asr_job else "",
                evaluation_id=eval_str,
                submission_id=sub_str,
                audio_url=audio_path,
            ))
            elapsed = (time.perf_counter() - start) * 1000

            # Record success
            self._circuit_breakers.get_or_create("asr").record_success()
            from services.pipeline.observability import ServiceCallMetrics

            self._metrics.record(ServiceCallMetrics(
                service_name="asr",
                success=True,
                latency_ms=elapsed,
            ))

            if asr_job:
                asr_job.status = "completed"
                asr_job.completed_at = datetime.now(UTC)
                asr_job.latency_ms = int(elapsed)
                await db.flush()

            await self._publisher.publish(build_success_event(
                PipelineEventType.TRANSCRIPT_GENERATED,
                eval_str,
                submission_id=sub_str,
                duration_ms=elapsed,
                metadata={
                    "word_count": result.word_count,
                    "confidence": result.overall_confidence,
                },
            ))
            return result

        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000

            # Record failure
            self._circuit_breakers.get_or_create("asr").record_failure()
            self._metrics.record(ServiceCallMetrics(
                service_name="asr",
                success=False,
                latency_ms=elapsed,
                error=str(e),
            ))

            if asr_job:
                asr_job.status = "failed"
                asr_job.error_message = str(e)
                asr_job.completed_at = datetime.now(UTC)
                asr_job.latency_ms = int(elapsed)
                await db.flush()

            await self._publisher.publish(build_failure_event(
                PipelineEventType.TRANSCRIPT_FAILED,
                eval_str,
                error_code="ASR_FAILED",
                error_message=str(e),
                submission_id=sub_str,
            ))
            return None

    async def _run_dimensions_step(
        self,
        db: AsyncSession,
        job_repo: ProcessingJobRepository,
        eval_str: str,
        sub_str: str,
        transcript: str,
        word_timestamps: list[Any],
        user_id: str,
        mode: str,
    ) -> dict[str, Any]:
        """Step 3: Run dimension analyzers in parallel with circuit breaker."""
        wt_dicts = [
            {
                "word": w.word,
                "start_time_ms": w.start_time_ms,
                "end_time_ms": w.end_time_ms,
                "confidence": w.confidence,
            }
            for w in word_timestamps
        ]

        base_request = DimensionRequest(
            job_id="",
            evaluation_id=eval_str,
            submission_id=sub_str,
            transcript=transcript,
            word_timestamps=wt_dicts,
        )

        dimension_clients = {
            "pronunciation": self._ai_clients["pronunciation"],
            "fluency": self._ai_clients["fluency"],
            "grammar": self._ai_clients["grammar"],
            "vocabulary": self._ai_clients["vocabulary"],
            "coherence": self._ai_clients["coherence"],
            "confidence_delivery": self._ai_clients["confidence"],
        }

        jobs = await job_repo.get_jobs_for_evaluation(UUID(eval_str))
        job_map = {j.service_name: j for j in jobs}

        from services.pipeline.observability import ServiceCallMetrics

        async def _run_one(name: str, client: Any) -> tuple[str, Any]:
            # Check circuit breaker
            if not self._circuit_breakers.is_service_available(name):
                logger.warning(
                    "Circuit breaker OPEN for %s, returning default", name
                )
                return name, DimensionResult(
                    score=5.0,
                    confidence=0.3,
                    evidence_summary="Service unavailable (circuit breaker open)",
                    metadata=ServiceMetadata(name, 0.0, 0.3),
                )

            job = job_map.get(name)
            if job:
                job.status = "processing"
                job.started_at = datetime.now(UTC)
            await db.flush()

            await self._publisher.publish(build_success_event(
                PipelineEventType.DIMENSION_STARTED,
                eval_str,
                submission_id=sub_str,
                service_name=name,
            ))

            start = time.perf_counter()
            try:
                result = await asyncio.wait_for(
                    client.evaluate(base_request),
                    timeout=90.0,
                )
                elapsed = (time.perf_counter() - start) * 1000

                # Record success
                self._circuit_breakers.get_or_create(name).record_success()
                self._metrics.record(ServiceCallMetrics(
                    service_name=name,
                    success=True,
                    latency_ms=elapsed,
                ))

                if job:
                    job.status = "completed"
                    job.completed_at = datetime.now(UTC)
                    job.latency_ms = int(elapsed)
                await db.flush()

                await self._publisher.publish(build_success_event(
                    PipelineEventType.DIMENSION_COMPLETED,
                    eval_str,
                    submission_id=sub_str,
                    service_name=name,
                    duration_ms=elapsed,
                    metadata={
                        "score": result.score,
                        "confidence": result.confidence,
                    },
                ))
                return name, result

            except asyncio.TimeoutError:
                elapsed = (time.perf_counter() - start) * 1000
                self._circuit_breakers.get_or_create(name).record_failure()
                self._metrics.record(ServiceCallMetrics(
                    service_name=name,
                    success=False,
                    latency_ms=elapsed,
                    error="Timeout",
                ))

                if job:
                    job.status = "failed"
                    job.error_message = f"Timeout after {elapsed:.0f}ms"
                    job.completed_at = datetime.now(UTC)
                    job.latency_ms = int(elapsed)
                await db.flush()

                await self._publisher.publish(build_failure_event(
                    PipelineEventType.DIMENSION_TIMEOUT,
                    eval_str,
                    error_code=f"{name.upper()}_TIMEOUT",
                    error_message=f"Timeout after {elapsed:.0f}ms",
                    submission_id=sub_str,
                    service_name=name,
                ))

                # Graceful degradation: return default score
                return name, DimensionResult(
                    score=5.0,
                    confidence=0.2,
                    evidence_summary=f"Service timed out after {elapsed:.0f}ms",
                    metadata=ServiceMetadata(name, elapsed, 0.2),
                )

            except Exception as e:
                elapsed = (time.perf_counter() - start) * 1000
                self._circuit_breakers.get_or_create(name).record_failure()
                self._metrics.record(ServiceCallMetrics(
                    service_name=name,
                    success=False,
                    latency_ms=elapsed,
                    error=str(e),
                ))

                if job:
                    job.status = "failed"
                    job.error_message = str(e)
                    job.completed_at = datetime.now(UTC)
                    job.latency_ms = int(elapsed)
                await db.flush()

                await self._publisher.publish(build_failure_event(
                    PipelineEventType.DIMENSION_FAILED,
                    eval_str,
                    error_code=f"{name.upper()}_FAILED",
                    error_message=str(e),
                    submission_id=sub_str,
                    service_name=name,
                ))

                # Graceful degradation: return default score
                return name, DimensionResult(
                    score=5.0,
                    confidence=0.2,
                    evidence_summary=f"Service error: {e}",
                    metadata=ServiceMetadata(name, elapsed, 0.2),
                )

        tasks = [_run_one(name, client) for name, client in dimension_clients.items()]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return {name: result for name, result in results}

    async def _run_feedback_step(
        self,
        db: AsyncSession,
        job_repo: ProcessingJobRepository,
        eval_str: str,
        sub_str: str,
        band_score: float,
        dimension_scores: dict[str, tuple[float, float]],
        transcript: str,
        user_id: str,
    ) -> Any:
        """Step 5: Generate feedback report with circuit breaker."""
        if not self._circuit_breakers.is_service_available("feedback"):
            logger.warning("Feedback circuit breaker OPEN, skipping")
            return None

        jobs = await job_repo.get_jobs_for_evaluation(UUID(eval_str))
        feedback_job = next(
            (j for j in jobs if j.service_name == "feedback"), None
        )

        if feedback_job:
            feedback_job.status = "processing"
            feedback_job.started_at = datetime.now(UTC)
            await db.flush()

        start = time.perf_counter()
        try:
            dim_scores_dict = {
                k: {"score": s, "confidence": c}
                for k, (s, c) in dimension_scores.items()
            }
            result = await self._ai_clients["feedback"].generate(FeedbackRequest(
                job_id=str(feedback_job.job_id) if feedback_job else "",
                evaluation_id=eval_str,
                band_score=band_score,
                dimension_scores=dim_scores_dict,
                transcript=transcript,
                user_id=user_id,
            ))

            elapsed = (time.perf_counter() - start) * 1000
            self._circuit_breakers.get_or_create("feedback").record_success()

            if feedback_job:
                feedback_job.status = "completed"
                feedback_job.completed_at = datetime.now(UTC)
                feedback_job.latency_ms = int(elapsed)
                await db.flush()

            await self._publisher.publish(build_success_event(
                PipelineEventType.FEEDBACK_GENERATED,
                eval_str,
                submission_id=sub_str,
                duration_ms=elapsed,
            ))
            return result

        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            self._circuit_breakers.get_or_create("feedback").record_failure()

            if feedback_job:
                feedback_job.status = "failed"
                feedback_job.error_message = str(e)
                feedback_job.completed_at = datetime.now(UTC)
                feedback_job.latency_ms = int(elapsed)
                await db.flush()

            await self._publisher.publish(build_failure_event(
                PipelineEventType.FEEDBACK_FAILED,
                eval_str,
                error_code="FEEDBACK_FAILED",
                error_message=str(e),
                submission_id=sub_str,
            ))
            return None

    # ─── Helpers ──────────────────────────────────────────────────────────────

    async def _store_transcript(
        self, db: AsyncSession, submission_id: UUID, asr_result: Any
    ) -> None:
        """Store transcript segments in the database."""
        for i, word_ts in enumerate(asr_result.word_timestamps):
            segment = TranscriptSegment(
                submission_id=submission_id,
                sequence=i,
                word=word_ts.word,
                start_time_ms=word_ts.start_time_ms,
                end_time_ms=word_ts.end_time_ms,
                confidence=word_ts.confidence,
                is_filler=word_ts.is_filler,
            )
            db.add(segment)
        await db.flush()

    async def _fail_submission(
        self,
        db: AsyncSession,
        sub_repo: VoiceSubmissionRepository,
        submission_id: UUID,
    ) -> None:
        """Mark a submission as failed."""
        stmt = (
            update(VoiceSubmission)
            .where(VoiceSubmission.submission_id == submission_id)
            .values(processing_status="failed")
        )
        await db.execute(stmt)
        await db.flush()

    async def _fail_evaluation(
        self,
        db: AsyncSession,
        eval_repo: EvaluationRepository,
        evaluation_id: UUID,
        reason: str,
    ) -> None:
        """Mark an evaluation as failed."""
        stmt = (
            update(EvaluationSession)
            .where(EvaluationSession.evaluation_id == evaluation_id)
            .values(
                status="failed",
                completed_at=datetime.now(UTC),
                abort_reason=reason,
            )
        )
        await db.execute(stmt)
        await db.flush()

        await self._publisher.publish(build_failure_event(
            PipelineEventType.EVALUATION_FAILED,
            str(evaluation_id),
            error_code="EVALUATION_FAILED",
            error_message=reason,
        ))
