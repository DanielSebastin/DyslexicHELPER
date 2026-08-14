"""Conductor — the orchestrator loop that decides which agent runs next.

Implements:
- Blackboard pattern (LearnerState)
- State-machine phases
- Rule-based routing (Layers 1-3)
- LLM meta-decision (Layer 4) for genuine ambiguity
- Guardrails (validity, regression, loop guard)
"""

import json
import uuid
from typing import Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.orchestrator.state import LearnerState, Phase
from app.training.llm import invoke_nova, extract_json

logger = structlog.get_logger()

# Max auto-advances before requiring user input (loop guard)
MAX_AUTO_STEPS = 10


class Conductor:
    """Central orchestrator — decides and dispatches the next agent."""

    async def advance(self, state: LearnerState, db: AsyncSession) -> LearnerState:
        """Run the orchestration loop until user input is needed.

        Returns the updated state with pending_input set if we need the user.
        """
        steps = 0
        while steps < MAX_AUTO_STEPS:
            steps += 1

            # 1. CHECK GATES — do we need user input?
            if state.pending_input:
                break

            # 2. DECIDE — which agent is runnable?
            action = self._decide(state)
            if action is None:
                break

            # 3. DISPATCH — run the agent
            state = await self._dispatch(action, state, db)

            # 4. GUARDRAILS
            state = self._guardrails(state)

        return state

    def _decide(self, state: LearnerState) -> Optional[str]:
        """Determine the next action based on current phase and state.

        Returns an action string or None if nothing is runnable.
        """
        p = state.phase

        if p == Phase.ONBOARDING:
            if state.domain and state.language:
                return "start_assessment"
            return None  # waiting for profile

        if p == Phase.ASSESSMENT:
            if state.sentences is None:
                return "generate_sentences"
            # Check which sentences need scoring
            for diff in ["EASY", "DOMAIN", "HARD"]:
                if diff not in state.sentences_scored:
                    state.pending_input = f"read_{diff}"
                    return None  # waiting for user audio
            # All scored → aggregate
            return "aggregate"

        if p == Phase.SCORING:
            return "aggregate"

        if p == Phase.FOCUS:
            # Clear any stale pending_input from prior phases
            if state.pending_input:
                state.pending_input = None
            if state.focus_parameters is None:
                return "select_focus"
            # Focus chosen → move to level planning (which gates on user selection)
            state.phase = Phase.LEVEL_PLANNING
            return None

        if p == Phase.LEVEL_PLANNING:
            # Gate: wait for the user to choose a level after scoring
            if not state.level_selected:
                state.pending_input = "select_level"
                return None
            if state.lessons is None:
                return "generate_level"
            return "start_lesson"

        if p == Phase.LESSON:
            if state.exercises is None:
                return "generate_exercises"
            return "start_exercise"

        if p == Phase.EXERCISE:
            state.pending_input = "read_exercise"
            return None  # waiting for user to read/speak

        if p == Phase.EVALUATION:
            # After exercise is evaluated, check if more exercises remain
            if state.exercise_index < len(state.exercises or []) - 1:
                return "next_exercise"
            return "complete_lesson"

        if p == Phase.REVIEW:
            return "review_and_advance"

        if p == Phase.COMPLETE:
            return None

        return None

    async def _dispatch(self, action: str, state: LearnerState, db: AsyncSession) -> LearnerState:
        """Invoke the agent for the given action."""
        logger.info("Orchestrator dispatch", action=action, phase=state.phase.value)
        state.last_action = action

        if action == "start_assessment":
            state.phase = Phase.ASSESSMENT
            state.last_agent = "orchestrator"

        elif action == "generate_sentences":
            from app.sentence_generation.service import sentence_generation_service

            sentence_set = await sentence_generation_service.generate(
                domain=state.domain,
                user_detail=state.grade,
                language=state.language,
                age_range=str(state.age),
            )
            state.sentences = [
                {"difficulty": s.difficulty, "text": s.text}
                for s in sentence_set.to_list()
            ]
            state.last_agent = "sentence_agent"
            # Now we need user to read EASY
            state.pending_input = "read_EASY"

        elif action == "aggregate":
            from app.scoring import aggregate_session, ParameterScores

            easy = ParameterScores.from_dict(state.per_sentence_scores.get("EASY", {}))
            domain = ParameterScores.from_dict(state.per_sentence_scores.get("DOMAIN", {}))
            hard = ParameterScores.from_dict(state.per_sentence_scores.get("HARD", {}))
            aggregated = aggregate_session(easy, domain, hard)
            state.aggregated_scores = aggregated.to_dict()
            state.phase = Phase.FOCUS
            state.last_agent = "aggregator"

        elif action == "select_focus":
            from app.focus_selection.service import focus_selection_service
            from app.scoring import ParameterScores

            scores = ParameterScores.from_dict(state.aggregated_scores or {})
            result = await focus_selection_service.select_focus(
                scores=scores,
                level_id=state.level_id,
                lesson_no=state.lesson_index,
            )
            state.focus_parameters = result.focus_parameters
            state.phase = Phase.LEVEL_PLANNING
            state.last_agent = "focus_agent"

        elif action == "generate_level":
            from app.training.agents import generate_level_lessons

            result = generate_level_lessons(state.level_id, state.focus_parameters)
            state.lessons = result["lessons"]
            state.lesson_index = 0
            state.last_agent = "level_agent"

        elif action == "plan_level":
            state.phase = Phase.LEVEL_PLANNING
            state.last_agent = "orchestrator"

        elif action == "start_lesson":
            state.phase = Phase.LESSON
            state.exercises = None
            state.exercise_index = 0
            state.exercise_results = []
            state.last_agent = "orchestrator"

        elif action == "generate_exercises":
            from app.training.agents import generate_exercises
            from app.db.repositories import TrainingRepository

            lesson_name = state.lessons[state.lesson_index]
            train_repo = TrainingRepository(db)

            # Build history from DB
            history = {}
            for param in (state.focus_parameters or []):
                history[param] = await train_repo.get_param_history(
                    state.user_id, state.level_id, param
                )

            source_text = None
            if state.material_chunks and state.active_chunk_index < len(state.material_chunks):
                source_text = state.material_chunks[state.active_chunk_index]

            result = generate_exercises(
                lesson_name=lesson_name,
                focus_parameters=state.focus_parameters or [],
                parameter_scores=state.aggregated_scores or {},
                parameter_history=history,
                source_text=source_text,
                level=state.level_id,
                domain=state.domain,
            )
            state.exercises = result["exercises"]
            state.exercise_index = 0
            state.phase = Phase.EXERCISE
            state.pending_input = "read_exercise"
            state.last_agent = "exercise_agent"

        elif action == "start_exercise":
            state.phase = Phase.EXERCISE
            state.pending_input = "read_exercise"
            state.last_agent = "orchestrator"

        elif action == "next_exercise":
            state.exercise_index += 1
            state.phase = Phase.EXERCISE
            state.pending_input = "read_exercise"
            state.last_agent = "orchestrator"

        elif action == "complete_lesson":
            state.phase = Phase.REVIEW
            state.last_agent = "orchestrator"

        elif action == "review_and_advance":
            state = await self._review(state, db)

        return state

    async def _review(self, state: LearnerState, db: AsyncSession) -> LearnerState:
        """Review stage: average exercise scores, advance lesson or level."""
        # Average exercise results into focus params
        if state.exercise_results:
            avg_scores: dict[str, list[float]] = {}
            for result in state.exercise_results:
                for p, v in result.items():
                    avg_scores.setdefault(p, []).append(v)
            lesson_avg = {p: sum(v)/len(v) for p, v in avg_scores.items()}

            # Blend into master scores
            if state.aggregated_scores:
                for p, new_val in lesson_avg.items():
                    old_val = state.aggregated_scores.get(p, new_val)
                    state.aggregated_scores[p] = round(0.5 * old_val + 0.5 * new_val, 4)

        # Advance lesson
        state.lesson_index += 1
        if state.lessons and state.lesson_index >= len(state.lessons):
            # Level complete → build an improvement report vs level start scores.
            summary = self._build_level_summary(state)
            state.level_summary = summary

            if state.level_id.isdigit():
                state.level_id = str(int(state.level_id) + 1)
            state.lesson_index = 0
            state.lessons = None
            state.exercises = None
            state.exercise_results = []
            state.level_selected = False           # require new level choice
            state.pending_input = "select_level"
            state.phase = Phase.LEVEL_PLANNING
            state.last_agent = "progression_agent"
            state.last_action = "level_complete_choose_next"
        else:
            # More lessons → next one
            state.exercises = None
            state.exercise_results = []
            state.phase = Phase.LESSON
            state.last_agent = "progression_agent"
            state.last_action = "lesson_complete_next"

        return state

    def _build_level_summary(self, state: LearnerState) -> dict:
        """Compare focus-parameter scores before vs after the level and build
        an improvement report with a motivational message."""
        before = state.level_start_scores or {}
        after = state.aggregated_scores or {}
        focus = state.focus_parameters or list(after.keys())

        improvements = []
        declines = []
        for p in focus:
            old = round(before.get(p, after.get(p, 0.0)), 2)
            new = round(after.get(p, old), 2)
            delta = round(new - old, 2)
            entry = {"parameter": p, "before": old, "after": new, "delta": delta}
            if delta > 0.01:
                improvements.append(entry)
            elif delta < -0.01:
                declines.append(entry)

        # Motivational message
        if improvements and not declines:
            msg = "Amazing work! Every focus skill improved. Keep it up!"
        elif improvements and declines:
            msg = "Good progress! Some skills grew stronger. Let's keep practicing the tricky ones."
        elif declines and not improvements:
            msg = "That was tough! Don't worry — every attempt makes your brain stronger. Try again!"
        else:
            msg = "Steady effort! Consistency is the key to becoming a confident reader."

        return {
            "level": state.level_id,
            "improvements": improvements,
            "declines": declines,
            "message": msg,
        }

    def _guardrails(self, state: LearnerState) -> LearnerState:
        """Safety checks after each dispatch."""
        # Validity gate — only during exercise/scoring phases
        # Don't block after aggregation or focus selection
        if state.phase in (Phase.EXERCISE, Phase.SCORING, Phase.ASSESSMENT):
            if "empty_audio" in state.flags or "too_short" in state.flags:
                state.pending_input = "re_read_exercise"
                state.flags = [f for f in state.flags if f not in ("empty_audio", "too_short")]

        # Clear low_confidence from blocking (it's informational, not blocking)
        # It was polluting the flow after aggregation
        if state.phase in (Phase.FOCUS, Phase.LEVEL_PLANNING, Phase.LESSON, Phase.REVIEW):
            state.flags = [f for f in state.flags if f != "low_confidence"]

        return state

    async def meta_decide(self, state: LearnerState) -> str:
        """Layer 4: LLM meta-decision for ambiguous situations.

        Asks Nova Lite: given the learner's state, what should the system do next?
        Only called when Layers 1-3 produce a tie or ambiguity.
        """
        prompt = f"""You are the orchestrator of a dyslexia training system.

The learner's current state:
- Phase: {state.phase.value}
- Level: {state.level_id}, Lesson: {state.lesson_index}, Exercise: {state.exercise_index}
- Focus parameters: {state.focus_parameters}
- Aggregated scores: {json.dumps(state.aggregated_scores or {}, indent=0)}
- Exercises completed this lesson: {len(state.exercise_results)}
- Flags: {state.flags}

Available actions:
1. "next_exercise" — give another exercise
2. "complete_lesson" — finish this lesson and move on
3. "re_assess" — run a fresh 3-sentence assessment
4. "escalate" — flag for human review (child struggling)
5. "encourage" — take a break, show encouragement

Pick the single best action for this learner RIGHT NOW. Consider their scores, 
flags, and progress. Fix root causes (working_memory blocks everything).

OUTPUT ONLY this JSON:
{{"action": "<one of the 5 options>", "reason": "<one sentence>"}}"""

        try:
            output = invoke_nova(prompt, max_tokens=100, temperature=0.2)
            result = extract_json(output)
            return result.get("action", "next_exercise")
        except Exception:
            return "next_exercise"  # safe default


# Singleton
conductor = Conductor()
