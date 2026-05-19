"""Financial API Solution Builder — a Deep Agent over the API catalog."""

import uuid
from dotenv import load_dotenv
from deepagents import create_deep_agent

from utils.prompts import (
    supervisor_sp,
    search_sp,
    architect_sp,
    implementation_sp,
)
from utils.tools import (
    search_catalog,
    get_api_detail,
    generate_snippet,
    create_app,
    request_credentials,
    subscribe_apis,
)

load_dotenv()

# ============================================================================
# Subagents — each owns its own scoped tool set
# ============================================================================
search_agent = {
    "name": "search_agent",
    "description": "Find catalog APIs that match a natural-language query.",
    "system_prompt": search_sp,
    "tools": [search_catalog, get_api_detail],
}

solution_architect_agent = {
    "name": "solution_architect_agent",
    "description": "Map a described financial application to a recommended set of APIs with prerequisites, sequencing, and alternatives.",
    "system_prompt": architect_sp,
    "tools": [search_catalog, get_api_detail],
}

implementation_agent = {
    "name": "implementation_agent",
    "description": "Drive marketplace application creation, environment selection, credentials, API subscription, and starter code generation.",
    "system_prompt": implementation_sp,
    "tools": [
        get_api_detail,
        create_app,
        request_credentials,
        subscribe_apis,
        generate_snippet,
    ],
}

# ============================================================================
# Instantiate Deep Agent — supervisor routes only, no direct domain tools
# ============================================================================
agent = create_deep_agent(
    model="anthropic:claude-sonnet-4-6",
    subagents=[search_agent, solution_architect_agent, implementation_agent],
    system_prompt=supervisor_sp,
)

# ============================================================================
# CLI loop
# ============================================================================
def cli():
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    print("Financial API Solution Builder — type your question, or 'exit' to quit.\n")
    while True:
        try:
            user_input = input("you ▸ ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            return
        result = agent.invoke({"messages": [{"role": "user", "content": user_input}]}, config=config)
        print(f"\nagent ▸ {result['messages'][-1].content}\n")


if __name__ == "__main__":
    cli()
