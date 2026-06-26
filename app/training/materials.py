"""PDF text extraction via AWS Textract — for grounded exercise generation."""

import time

import boto3
import structlog

from app.config import settings

logger = structlog.get_logger()


class TextractService:
    """Extract text from PDFs stored in S3 using AWS Textract (async)."""

    def __init__(self):
        self._textract = boto3.client("textract", region_name=settings.aws_region)
        self._s3 = boto3.client("s3", region_name=settings.aws_region)

    def upload_pdf(self, file_bytes: bytes, s3_key: str) -> None:
        """Upload a PDF to S3."""
        self._s3.put_object(
            Bucket=settings.s3_audio_bucket,
            Key=s3_key,
            Body=file_bytes,
            ContentType="application/pdf",
        )

    def extract_text(self, s3_key: str) -> str:
        """Run Textract async text detection on an S3 PDF and return full text.

        Handles multi-page PDFs and paginated Textract results.
        """
        start = self._textract.start_document_text_detection(
            DocumentLocation={
                "S3Object": {"Bucket": settings.s3_audio_bucket, "Name": s3_key}
            }
        )
        job_id = start["JobId"]
        logger.info("Textract job started", job=job_id, key=s3_key)

        # Poll until done (max ~90s)
        status = "IN_PROGRESS"
        for _ in range(90):
            resp = self._textract.get_document_text_detection(JobId=job_id)
            status = resp["JobStatus"]
            if status in ("SUCCEEDED", "FAILED"):
                break
            time.sleep(1)

        if status != "SUCCEEDED":
            raise RuntimeError(f"Textract job did not succeed: {status}")

        # Collect all LINE blocks across paginated results
        lines: list[str] = []
        next_token = None
        while True:
            kwargs = {"JobId": job_id}
            if next_token:
                kwargs["NextToken"] = next_token
            page = self._textract.get_document_text_detection(**kwargs)
            for block in page.get("Blocks", []):
                if block["BlockType"] == "LINE":
                    lines.append(block.get("Text", ""))
            next_token = page.get("NextToken")
            if not next_token:
                break

        return "\n".join(lines)

    @staticmethod
    def chunk_text(text: str, words_per_chunk: int = 400) -> list[str]:
        """Split text into word-bounded chunks for exercise grounding."""
        words = text.split()
        if not words:
            return []
        chunks = []
        for i in range(0, len(words), words_per_chunk):
            chunks.append(" ".join(words[i : i + words_per_chunk]))
        return chunks


textract_service = TextractService()
