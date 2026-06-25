"""Focus parameter selection via Amazon Bedrock Nova Lite."""

import json

import boto3

from app.config import settings
from app.focus_selection.models import FocusResult
from app.scoring.models import PARAMETER_NAMES, ParameterScores

FOCUS_PROMPT_TEMPLATE = """You are an expert dyslexia learning coach.

You will receive 15 cognitive-linguistic attribute scores for a dyslexic user,
each between 0.0 (severe difficulty) and 1.0 (no difficulty), along with
level_id and lesson_no.

SELECTION LOGIC for focus_parameters:
- Score below 0.4       → critical, always include
- Score between 0.4–0.6 → include only if it blocks a critical parameter from improving
  (example: working_memory blocks phonological_awareness,
            decoding_ability blocks spelling_accuracy)
- Score above 0.6       → ignore
- Never pick more than 3 parameters
- If more than 3 are critical, pick the 3 with the strongest dependency chain
  (fix the root cause first, not the surface symptom)

DEPENDENCY CHAIN (use to resolve ties):
phoneme_accuracy → phonological_awareness → decoding_ability → word_recognition → reading_fluency
working_memory → all parameters (root blocker — always prioritized)
orthographic_processing → spelling_accuracy
hesitation_pattern → reading_fluency

User scores:
{scores_json}

level_id: {level_id}
lesson_no: {lesson_no}

OUTPUT ONLY this JSON, nothing else:
{{"focus_parameters": ["<2 to 3 parameter names>"]}}"""


class FocusSelectionService:
    """Select focus parameters for next training session."""

    def __init__(self):
        self._client = boto3.client(
            "bedrock-runtime", region_name=settings.bedrock_region
        )

    async def select_focus(
        self,
        scores: ParameterScores,
        level_id: str,
        lesson_no: int,
    ) -> FocusResult:
        """Select 2-3 focus parameters based on scores.

        Args:
            scores: Session-level 15 parameter scores.
            level_id: Current level.
            lesson_no: Current lesson number.

        Returns:
            FocusResult with selected parameters.
        """
        scores_dict = scores.to_dict()
        prompt = FOCUS_PROMPT_TEMPLATE.format(
            scores_json=json.dumps(scores_dict, indent=2),
            level_id=level_id,
            lesson_no=lesson_no,
        )

        body = json.dumps({
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}],
                }
            ],
            "inferenceConfig": {
                "max_new_tokens": 200,
                "temperature": settings.bedrock_focus_temperature,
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

        # Parse JSON from LLM output
        try:
            result = json.loads(output_text.strip())
            focus_params = result.get("focus_parameters", [])
        except (json.JSONDecodeError, KeyError):
            # Fallback: try to extract JSON from text
            import re
            match = re.search(r'\{.*"focus_parameters".*\}', output_text, re.DOTALL)
            if match:
                result = json.loads(match.group())
                focus_params = result.get("focus_parameters", [])
            else:
                # Default fallback: pick lowest scoring parameters
                focus_params = self._fallback_selection(scores_dict)

        return self.validate_result(FocusResult(focus_parameters=focus_params), scores)

    def validate_result(
        self, result: FocusResult, scores: ParameterScores
    ) -> FocusResult:
        """Validate and enforce focus selection rules.

        - Max 3 parameters
        - All names must be valid
        - working_memory < 0.4 must always be included
        """
        # Filter to valid parameter names only
        valid_params = [p for p in result.focus_parameters if p in PARAMETER_NAMES]

        # Enforce max 3
        valid_params = valid_params[:3]

        # Enforce working_memory root blocker rule
        scores_dict = scores.to_dict()
        if scores_dict.get("working_memory", 1.0) < 0.4:
            if "working_memory" not in valid_params:
                if len(valid_params) >= 3:
                    valid_params[2] = "working_memory"
                else:
                    valid_params.append("working_memory")

        return FocusResult(focus_parameters=valid_params)

    def _fallback_selection(self, scores_dict: dict[str, float]) -> list[str]:
        """Fallback: select lowest-scoring parameters."""
        sorted_params = sorted(scores_dict.items(), key=lambda x: x[1])
        return [p[0] for p in sorted_params[:3] if p[1] < 0.6]


# Singleton instance
focus_selection_service = FocusSelectionService()
