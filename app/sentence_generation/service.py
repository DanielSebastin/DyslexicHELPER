"""Sentence generation service using Amazon Bedrock (Nova Lite)."""

import json
import re

import boto3

from app.config import settings
from app.sentence_generation.models import SentenceItem, SentenceSet
from app.sentence_generation.prompts import build_prompt


class SentenceGenerationService:
    """Generate assessment sentences via Amazon Bedrock Nova Lite."""

    def __init__(self):
        self._client = boto3.client(
            "bedrock-runtime", region_name=settings.bedrock_region
        )

    async def generate(
        self,
        domain: str,
        user_detail: str,
        language: str,
        age_range: str = "",
    ) -> SentenceSet:
        """Generate 3 assessment sentences for a child user.

        Args:
            domain: Selected domain.
            user_detail: Grade/class.
            language: Language code.
            age_range: Age range.

        Returns:
            SentenceSet with EASY, DOMAIN, HARD sentences.

        Raises:
            ValueError: If LLM output cannot be parsed.
        """
        prompt = build_prompt(domain, user_detail, language, age_range)

        body = json.dumps({
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}],
                }
            ],
            "inferenceConfig": {
                "max_new_tokens": 500,
                "temperature": settings.bedrock_sentence_temperature,
                "top_p": 0.9,
            },
        })

        response = self._client.invoke_model(
            modelId=settings.bedrock_model_id,
            contentType="application/json",
            accept="application/json",
            body=body,
        )

        response_body = json.loads(response["body"].read())
        output_text = response_body["output"]["message"]["content"][0]["text"]

        return self.parse_response(output_text)

    def parse_response(self, output: str) -> SentenceSet:
        """Parse LLM output into labeled sentences.

        Expected format:
            [EASY] <sentence>
            [DOMAIN] <sentence>
            [HARD] <sentence>

        Raises:
            ValueError: If format is invalid.
        """
        easy_match = re.search(r"\[EASY\]\s*(.+?)(?:\n|$)", output)
        domain_match = re.search(r"\[DOMAIN\]\s*(.+?)(?:\n|$)", output)
        hard_match = re.search(r"\[HARD\]\s*(.+?)(?:\n|$)", output)

        if not all([easy_match, domain_match, hard_match]):
            raise ValueError(
                f"Failed to parse sentence output. Expected [EASY], [DOMAIN], [HARD] labels. Got: {output[:200]}"
            )

        return SentenceSet(
            easy=SentenceItem(difficulty="EASY", text=easy_match.group(1).strip()),
            domain=SentenceItem(difficulty="DOMAIN", text=domain_match.group(1).strip()),
            hard=SentenceItem(difficulty="HARD", text=hard_match.group(1).strip()),
        )

    def validate_output(self, sentences: SentenceSet, language: str) -> bool:
        """Validate sentence set constraints.

        Returns:
            True if valid, False otherwise.
        """
        for sentence in sentences.to_list():
            if not sentence.text or len(sentence.text.strip()) == 0:
                return False
        return True


# Singleton instance
sentence_generation_service = SentenceGenerationService()
