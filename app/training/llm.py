"""Shared Bedrock Nova Lite invocation helper for training agents."""

import json
import re

import boto3

from app.config import settings

_client = boto3.client("bedrock-runtime", region_name=settings.bedrock_region)


def invoke_nova(prompt: str, max_tokens: int = 600, temperature: float = 0.4) -> str:
    """Invoke Nova Lite with a single user prompt and return the text output."""
    body = json.dumps({
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {
            "max_new_tokens": max_tokens,
            "temperature": temperature,
            "top_p": 0.9,
        },
    })
    response = _client.invoke_model(
        modelId=settings.bedrock_model_id,
        contentType="application/json",
        accept="application/json",
        body=body,
    )
    response_body = json.loads(response["body"].read())
    return response_body["output"]["message"]["content"][0]["text"]


def extract_json(text: str) -> dict:
    """Extract the first JSON object from LLM text output."""
    text = text.strip()
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError(f"No valid JSON found in LLM output: {text[:200]}")
