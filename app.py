"""Streamlit UI for the Financial API Solution Builder."""

import base64
import os
import uuid
from collections import defaultdict

import streamlit as st
from dotenv import load_dotenv

from utils.tools import CATALOG

load_dotenv()

PREVIEW_CHARS = 3000
DEPLOYMENT_URL = os.getenv("LANGSMITH_DEPLOYMENT_URL", "").strip()
ASSISTANT_ID = "agent"

st.set_page_config(page_title="Financial API Solution Builder", page_icon="🔌", layout="wide")


# ----------------------------------------------------------------------------
# Agent client — remote if LANGSMITH_DEPLOYMENT_URL is set, else local
# ----------------------------------------------------------------------------

@st.cache_resource
def get_remote_client():
    from langgraph_sdk import get_sync_client
    return get_sync_client(url=DEPLOYMENT_URL)


@st.cache_resource
def get_local_agent():
    from main import agent
    return agent


def invoke_agent(user_input: str) -> dict:
    payload = {"messages": [{"role": "user", "content": user_input}]}
    if DEPLOYMENT_URL:
        client = get_remote_client()
        if not st.session_state.get("remote_thread_id"):
            thread = client.threads.create()
            st.session_state["remote_thread_id"] = thread["thread_id"]
        return client.runs.wait(
            st.session_state["remote_thread_id"],
            ASSISTANT_ID,
            input=payload,
        )
    return get_local_agent().invoke(
        payload,
        config={"configurable": {"thread_id": st.session_state["thread_id"]}},
    )


def _last_message_content(result: dict) -> str:
    last = result["messages"][-1]
    # Remote SDK returns dicts; local agent returns Message objects.
    return last["content"] if isinstance(last, dict) else last.content


# ----------------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------------

def _init_session() -> None:
    st.session_state.setdefault("thread_id", str(uuid.uuid4()))
    st.session_state.setdefault("remote_thread_id", None)
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("files", {})


def _reset_thread() -> None:
    st.session_state["thread_id"] = str(uuid.uuid4())
    st.session_state["remote_thread_id"] = None
    st.session_state["messages"] = []
    st.session_state["files"] = {}


_init_session()


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### Deployment")
    if DEPLOYMENT_URL:
        st.success(f"🟢 Remote\n\n`{DEPLOYMENT_URL}`")
    else:
        st.info("⚪ Local agent\n\nSet `LANGSMITH_DEPLOYMENT_URL` to use a deployed graph.")
    st.button("Reset conversation", on_click=_reset_thread, use_container_width=True)

    st.markdown("### API Catalog")
    by_category: dict[str, list[dict]] = defaultdict(list)
    for api in CATALOG:
        by_category[api["category"]].append(api)
    for category in sorted(by_category):
        apis = by_category[category]
        with st.expander(f"{category} ({len(apis)})", expanded=False):
            for api in apis:
                st.markdown(
                    f"**{api['name']}** &nbsp; `{api['id']}`  \n"
                    f"_{api['tier']} · {api['product_family']}_  \n"
                    f"{api['when_to_use']}"
                )


# ----------------------------------------------------------------------------
# Main: chat
# ----------------------------------------------------------------------------

st.title("Financial API Solution Builder")
st.caption("Search APIs · design solutions · stand up an integration.")

for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Ask about an API, describe what you want to build, or start an integration...")
if user_input:
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = invoke_agent(user_input)
        reply = _last_message_content(result)
        st.markdown(reply)
    st.session_state["messages"].append({"role": "assistant", "content": reply})
    st.session_state["files"] = result.get("files", {}) or {}
    st.rerun()


# ----------------------------------------------------------------------------
# Artifacts panel
# ----------------------------------------------------------------------------

def _decode(file_data: dict) -> tuple[str, bytes]:
    encoding = file_data.get("encoding", "utf-8")
    content = file_data.get("content", "")
    if encoding == "base64":
        try:
            raw = base64.b64decode(content)
            return raw.decode("utf-8", errors="replace"), raw
        except (ValueError, TypeError):
            return "[binary file — preview unavailable]", b""
    return content, content.encode("utf-8")


files = st.session_state["files"]
if files:
    st.markdown("---")
    st.markdown("### Saved artifacts")
    for path in sorted(files):
        preview, raw_bytes = _decode(files[path])
        with st.expander(f"📄 `{path}`"):
            truncated = preview[:PREVIEW_CHARS]
            if len(preview) > PREVIEW_CHARS:
                truncated += "\n\n… [truncated]"
            st.code(truncated)
            st.download_button(
                "Download",
                data=raw_bytes,
                file_name=path.lstrip("/"),
                key=f"dl_{path}",
            )
