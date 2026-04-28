import json
import time
import boto3
from src.config import AWS_REGION, AWS_BEDROCK_MODEL
from src.logger import get_logger

logger = get_logger(__name__)

_client = boto3.client("bedrock-runtime", region_name=AWS_REGION)


def get_bedrock_response(prompt: str, temperature: float = 0.7, max_tokens: int = 300) -> dict:
    logger.info("Calling Bedrock model=%s max_tokens=%d", AWS_BEDROCK_MODEL, max_tokens)
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    try:
        t0 = time.perf_counter()
        response = _client.invoke_model(
            modelId=AWS_BEDROCK_MODEL,
            body=json.dumps(body),
            contentType="application/json",
            accept="application/json",
        )
        latency_ms = (time.perf_counter() - t0) * 1000
        result = json.loads(response["body"].read())
        content = result.get("content", [])
        if not content or not isinstance(content, list):
            raise ValueError(f"Unexpected Bedrock response shape: {result}")
        usage = result.get("usage", {})
        input_tokens = usage.get("input_tokens", 0)
        output_tokens = usage.get("output_tokens", 0)
        response_text = content[0]["text"]
        logger.info(
            "Bedrock call complete model=%s input_tokens=%d output_tokens=%d response_chars=%d latency_ms=%.1f",
            AWS_BEDROCK_MODEL, input_tokens, output_tokens, len(response_text), latency_ms,
        )
        return {
            "text": response_text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency_ms": latency_ms,
        }
    except Exception as e:
        logger.error("Bedrock call failed: %s", e)
        raise
