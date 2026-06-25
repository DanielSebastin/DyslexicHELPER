"""WebSocket streaming endpoint for real-time audio transcription."""

import uuid

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import settings

logger = structlog.get_logger()

router = APIRouter()


@router.websocket("/stream/{session_id}/{difficulty}")
async def stream_audio(
    websocket: WebSocket,
    session_id: uuid.UUID,
    difficulty: str,
):
    """WebSocket endpoint for real-time audio streaming via AWS Transcribe.

    Protocol:
        1. Client connects with session_id and difficulty in path.
        2. Client sends config JSON: {"language": "en-US"}  (optional)
        3. Client sends binary audio chunks (PCM 16-bit, 16kHz, mono).
        4. Server forwards to Transcribe and returns word events as JSON.
        5. Client sends text "END" to signal completion.
        6. Server sends final transcript and closes.

    Word events sent to client:
        {"type": "partial"|"final", "transcript": str, "words": [...]}
    """
    await websocket.accept()
    logger.info("WS connected", session_id=str(session_id), difficulty=difficulty)

    language = settings_default_language = "en-US"

    try:
        from amazon_transcribe.client import TranscribeStreamingClient
        from amazon_transcribe.handlers import TranscriptResultStreamHandler
        from amazon_transcribe.model import TranscriptEvent
    except ImportError:
        await websocket.send_json({
            "type": "error",
            "message": "amazon-transcribe SDK not installed. Run: pip install amazon-transcribe",
        })
        await websocket.close()
        return

    # Collected final words across the stream
    collected_words: list[dict] = []
    final_transcript_parts: list[str] = []

    class Handler(TranscriptResultStreamHandler):
        async def handle_transcript_event(self, transcript_event: TranscriptEvent):
            results = transcript_event.transcript.results
            for result in results:
                for alt in result.alternatives:
                    words = []
                    if alt.items:
                        for item in alt.items:
                            words.append({
                                "word": item.content,
                                "start_ms": int((item.start_time or 0) * 1000),
                                "end_ms": int((item.end_time or 0) * 1000),
                                "confidence": getattr(item, "confidence", None) or 1.0,
                            })
                    event_type = "partial" if result.is_partial else "final"
                    if not result.is_partial:
                        final_transcript_parts.append(alt.transcript)
                        collected_words.extend(words)
                    await websocket.send_json({
                        "type": event_type,
                        "transcript": alt.transcript,
                        "words": words,
                    })

    client = TranscribeStreamingClient(region=settings.aws_region)

    stream = await client.start_stream_transcription(
        language_code=language,
        media_sample_rate_hz=settings.transcribe_sample_rate,
        media_encoding="pcm",
    )

    handler = Handler(stream.output_stream)

    import asyncio

    async def write_audio():
        """Read audio chunks from client WebSocket and send to Transcribe."""
        try:
            while True:
                message = await websocket.receive()
                if "text" in message:
                    if message["text"] == "END":
                        break
                elif "bytes" in message:
                    await stream.input_stream.send_audio_event(
                        audio_chunk=message["bytes"]
                    )
        finally:
            await stream.input_stream.end_stream()

    try:
        await asyncio.gather(write_audio(), handler.handle_events())

        # Send final aggregated result
        await websocket.send_json({
            "type": "complete",
            "transcript": " ".join(final_transcript_parts).strip(),
            "words": collected_words,
        })
    except WebSocketDisconnect:
        logger.info("WS disconnected", session_id=str(session_id))
    except Exception as e:
        logger.error("WS error", error=str(e), session_id=str(session_id))
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        logger.info("WS session ended", session_id=str(session_id), words=len(collected_words))
