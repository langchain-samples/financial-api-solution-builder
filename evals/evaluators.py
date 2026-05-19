"""Evaluators: one code-based and one LLM-as-judge."""

from typing import TypedDict
from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage


class JudgeVerdict(TypedDict):
    score: int  # 1-5
    reason: str


judge_llm = init_chat_model("anthropic:claude-sonnet-4-6").with_structured_output(JudgeVerdict)

JUDGE_PROMPT = """You are grading a response from a financial API integration assistant.

USER REQUEST:
{query}

ASSISTANT RESPONSE:
{response}

GRADING RUBRIC:
{rubric}

Score 1 (poor) to 5 (excellent) on whether the response satisfies the rubric. Be strict: deduct for missing APIs, missing prerequisites, fabricated ids, or skipped steps. Return JSON with `score` and a one-sentence `reason`."""


def _final_text(outputs: dict) -> str:
    msgs = outputs.get("messages") or []
    if not msgs:
        return ""
    last = msgs[-1]
    if isinstance(last, AIMessage):
        return last.content if isinstance(last.content, str) else str(last.content)
    return getattr(last, "content", str(last))


def mentions_expected_apis(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """True if the final response mentions every expected api_id."""
    expected = reference_outputs.get("expected_apis", [])
    response = _final_text(outputs)
    missing = [aid for aid in expected if aid not in response]
    return {
        "key": "mentions_expected_apis",
        "score": 1.0 if not missing else 0.0,
        "comment": "all expected ids present" if not missing else f"missing: {missing}",
    }


def helpfulness_judge(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """LLM grades the response against the example rubric on a 1-5 scale."""
    query = inputs.get("query", "")
    rubric = reference_outputs.get("rubric", "Response should accurately and concisely answer the request.")
    response = _final_text(outputs)
    verdict = judge_llm.invoke(JUDGE_PROMPT.format(query=query, response=response, rubric=rubric))
    return {
        "key": "helpfulness",
        "score": verdict["score"] / 5.0,
        "comment": verdict["reason"],
    }


evaluators = [mentions_expected_apis, helpfulness_judge]
