"""Run the Financial API Solution Builder MVP experiment against the dataset."""

import uuid
from dotenv import load_dotenv
from langsmith import Client

from evals.create_dataset import DATASET_NAME
from evals.evaluators import evaluators
from main import agent

load_dotenv()


def run_agent(inputs: dict) -> dict:
    """Wrap the agent so LangSmith can call it on each dataset example."""
    return agent.invoke(
        {"messages": [{"role": "user", "content": inputs["query"]}]},
        config={"configurable": {"thread_id": str(uuid.uuid4())}},
    )


if __name__ == "__main__":
    client = Client()
    client.evaluate(
        run_agent,
        data=DATASET_NAME,
        evaluators=evaluators,
        experiment_prefix="fapi-builder-mvp-sonnet",
        description="Baseline Financial API Solution Builder with deepagents (Sonnet 4.6).",
    )
