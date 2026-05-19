"""Create the LangSmith dataset with one example per workflow."""

from dotenv import load_dotenv
from langsmith import Client

load_dotenv()

DATASET_NAME = "financial-api-builder-mvp"

EXAMPLES = [
    # Workflow 1: Natural Language Search
    {
        "inputs": {"query": "Which API should I use to send instant payments 24/7?"},
        "outputs": {
            "expected_apis": ["payments.rtp"],
            "intent": "search",
            "rubric": "Response should identify Payments - Real-Time (RTP/FedNow) as the right API and explain when to use it vs. ACH/wire.",
        },
    },
    # Workflow 2: Solution-to-API Mapping
    {
        "inputs": {"query": "I want to build a neobank that lets customers open accounts, send payments, and view a reconciled transaction history."},
        "outputs": {
            "expected_apis": [
                "identity.kyc",
                "accounts.core",
                "accounts.balances",
                "payments.ach",
                "reconciliation.feed",
            ],
            "intent": "solution_mapping",
            "rubric": "Response should recommend the listed APIs, surface KYC and Accounts as prerequisites for Payments, give a numbered build order, and note any Premium-tier alternatives.",
        },
    },
    # Workflow 3: Guided Implementation
    {
        "inputs": {"query": "Create a marketplace application called 'demo-neobank' in sandbox, subscribe it to accounts.core and payments.ach, and show me a Python snippet for opening an account."},
        "outputs": {
            "expected_apis": ["accounts.core", "payments.ach"],
            "intent": "implementation",
            "rubric": "Response should walk through create_app, request_credentials (sandbox), subscribe_apis with both ids, and produce a Python snippet for accounts.core. Must flag credentials as demo placeholders.",
        },
    },
]


def main() -> None:
    client = Client()
    if any(client.list_datasets(dataset_name=DATASET_NAME)):
        print(f"Dataset '{DATASET_NAME}' already exists. Skipping.")
        return
    dataset = client.create_dataset(
        dataset_name=DATASET_NAME,
        description="MVP eval set for the Financial API Solution Builder agent — one example per core workflow.",
    )
    client.create_examples(dataset_id=dataset.id, examples=EXAMPLES)
    print(f"Created dataset '{DATASET_NAME}' with {len(EXAMPLES)} examples.")


if __name__ == "__main__":
    main()
