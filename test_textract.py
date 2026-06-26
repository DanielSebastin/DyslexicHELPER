"""Quick test: does Textract permission work, and is the table ready?"""

import asyncio
import boto3

from app.config import settings


def test_textract_permission():
    """Check Textract is callable (permission test)."""
    client = boto3.client("textract", region_name=settings.aws_region)
    try:
        # Call with a non-existent key — we only care about the error TYPE
        client.start_document_text_detection(
            DocumentLocation={
                "S3Object": {"Bucket": settings.s3_audio_bucket, "Name": "nonexistent.pdf"}
            }
        )
        print("Textract: unexpectedly succeeded (key exists?)")
    except client.exceptions.InvalidS3ObjectException:
        print("Textract PERMISSION OK (got InvalidS3Object — expected, no such key)")
    except client.exceptions.ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "AccessDeniedException":
            print("Textract ACCESS DENIED — your IAM creds lack Textract permission")
        else:
            print(f"Textract error (likely OK for permission): {code}")
    except Exception as e:
        print(f"Textract: {type(e).__name__}: {e}")


async def test_table():
    """Check learning_materials table exists."""
    from sqlalchemy import text
    from app.db.engine import engine
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1 FROM learning_materials LIMIT 1"))
        print("Table learning_materials: EXISTS")
    except Exception as e:
        print(f"Table learning_materials: MISSING -> run 'python create_tables.py --reset' ({type(e).__name__})")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    test_textract_permission()
    asyncio.run(test_table())
