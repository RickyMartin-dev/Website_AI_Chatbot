import os
import json
from datetime import datetime
from src.logger import get_logger

logger = get_logger(__name__)

S3_BUCKET = os.getenv("S3_BUCKET_NAME")

try:
    import boto3
    s3 = boto3.client("s3")
except Exception:
    s3 = None


def log_to_s3(
    input_text: str,
    output_text: str,
    session_id: str = "",
    request_id: str = "",
    input_tokens: int = 0,
    output_tokens: int = 0,
    latency_ms: float = 0.0,
) -> None:
    if not s3 or not S3_BUCKET:
        return
    log_data = {
        "timestamp": datetime.utcnow().isoformat(),
        "request_id": request_id,
        "session_id": session_id,
        "input": input_text,
        "output": output_text,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
    }
    filename = f"logs/{datetime.utcnow().isoformat()}.json"
    try:
        s3.put_object(
            Bucket=S3_BUCKET,
            Key=filename,
            Body=json.dumps(log_data),
            ContentType="application/json",
        )
    except Exception as e:
        logger.warning("S3 log write failed: %s", e)
