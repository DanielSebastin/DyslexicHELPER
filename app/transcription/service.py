"""AWS Transcribe streaming service."""

import structlog

from app.config import settings

logger = structlog.get_logger()


class TranscriptionService:
    """Manage AWS Transcribe streaming sessions."""

    def get_vocabulary_name(self, domain: str, language: str) -> str:
        """Build vocabulary name from convention.

        Format: <domain>_<language>_vocab
        """
        # Normalize: lowercase, replace hyphens
        clean_domain = domain.lower().replace(" ", "_")
        clean_language = language.lower().replace("-", "_")
        return f"{clean_domain}_{clean_language}_vocab"

    def get_transcribe_config(
        self, language: str, vocab_name: str | None = None
    ) -> dict:
        """Build Transcribe streaming configuration.

        Args:
            language: BCP 47 language code.
            vocab_name: Custom vocabulary name (if READY).

        Returns:
            Configuration dict for Transcribe streaming.
        """
        config = {
            "LanguageCode": language,
            "MediaEncoding": settings.transcribe_media_encoding,
            "MediaSampleRateHertz": settings.transcribe_sample_rate,
            "EnablePartialResultsStabilization": True,
            "PartialResultsStability": "high",
        }

        if vocab_name:
            config["VocabularyName"] = vocab_name

        return config


# Singleton instance
transcription_service = TranscriptionService()


# ---------------------------------------------------------------------------
# Batch transcription service (for uploaded audio files)
# ---------------------------------------------------------------------------

import time
import uuid

import boto3
import httpx


class BatchTranscriptionService:
    """Run AWS Transcribe batch jobs on uploaded audio files."""

    def __init__(self):
        self._transcribe = boto3.client("transcribe", region_name=settings.aws_region)
        self._s3 = boto3.client("s3", region_name=settings.aws_region)

    def upload_audio(self, file_bytes: bytes, s3_key: str, content_type: str) -> str:
        """Upload audio bytes to S3 and return the S3 URI."""
        self._s3.put_object(
            Bucket=settings.s3_audio_bucket,
            Key=s3_key,
            Body=file_bytes,
            ContentType=content_type,
        )
        return f"s3://{settings.s3_audio_bucket}/{s3_key}"

    def transcribe_audio(
        self,
        s3_uri: str,
        language: str,
        media_format: str,
        vocab_name: str | None = None,
    ) -> dict:
        """Run a Transcribe batch job and return parsed results."""
        job_name = f"dyslexia-{uuid.uuid4().hex}"

        settings_block: dict = {"ShowAlternatives": False}
        if vocab_name:
            settings_block["VocabularyName"] = vocab_name

        self._transcribe.start_transcription_job(
            TranscriptionJobName=job_name,
            Media={"MediaFileUri": s3_uri},
            MediaFormat=media_format,
            LanguageCode=language,
            Settings=settings_block,
        )

        logger.info("Transcribe job started", job=job_name, uri=s3_uri)

        transcript_uri = None
        for _ in range(60):
            resp = self._transcribe.get_transcription_job(
                TranscriptionJobName=job_name
            )
            status = resp["TranscriptionJob"]["TranscriptionJobStatus"]
            if status == "COMPLETED":
                transcript_uri = resp["TranscriptionJob"]["Transcript"][
                    "TranscriptFileUri"
                ]
                break
            if status == "FAILED":
                reason = resp["TranscriptionJob"].get("FailureReason", "unknown")
                raise RuntimeError(f"Transcribe job failed: {reason}")
            time.sleep(1)

        if transcript_uri is None:
            raise TimeoutError("Transcribe job did not complete in time")

        with httpx.Client(timeout=30) as client:
            result = client.get(transcript_uri)
            result.raise_for_status()
            transcript_data = result.json()

        return self._parse_transcript(transcript_data)

    def _parse_transcript(self, data: dict) -> dict:
        """Parse Transcribe batch output into pipeline-ready format."""
        results = data["results"]
        full_transcript = results["transcripts"][0]["transcript"]

        word_timestamps: list[dict] = []
        word_confidence: list[float] = []
        max_end_time = 0.0

        for item in results["items"]:
            if item["type"] != "pronunciation":
                continue
            alt = item["alternatives"][0]
            start_ms = int(float(item["start_time"]) * 1000)
            end_ms = int(float(item["end_time"]) * 1000)
            confidence = float(alt["confidence"])

            word_timestamps.append(
                {"word": alt["content"], "start_ms": start_ms, "end_ms": end_ms}
            )
            word_confidence.append(confidence)
            max_end_time = max(max_end_time, float(item["end_time"]))

        return {
            "transcript": full_transcript,
            "word_timestamps": word_timestamps,
            "word_confidence": word_confidence,
            "audio_duration_seconds": max_end_time if max_end_time > 0 else 0.1,
        }


batch_transcription_service = BatchTranscriptionService()
