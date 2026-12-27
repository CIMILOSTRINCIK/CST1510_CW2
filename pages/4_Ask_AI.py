"""
pages/4_Ask_AI.py - Week 12: chat with an AI about your data.
"""

import os

import streamlit as st

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.session import require_login

st.set_page_config(page_title="Ask AI", layout="wide")
require_login()

if st.session_state["role"] != "admin":
    st.warning("Only admins can use the AI service.")
    st.stop()


def find_api_key():
    """Look in an environment variable first, then in .streamlit/secrets.toml."""
    key = os.environ.get("AI_API_KEY")
    if key:
        return key
    try:
        return st.secrets.get("AI_API_KEY")
    except FileNotFoundError:
        return None


st.title("Ask AI about the COVID-19 data")
st.caption(f"Provider: {AI_PROVIDER}. Questions are sent with a summary of the COVID data and recent messages.")

api_key = find_api_key()
if not api_key:
    st.info("Add AI_API_KEY to .streamlit/secrets.toml or set the environment variable, then restart.")
    st.stop()

conn = connect_database()
df = get_all_records(conn)
conn.close()
if df.empty:
    st.info("There are no records to analyse yet.")
    st.stop()

if "ai_chat" not in st.session_state:
    st.session_state["ai_chat"] = []

for message in st.session_state["ai_chat"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask a question about the data", max_chars=1000)
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Thinking..."):
        answer = ask_ai(question, df, api_key, st.session_state["ai_chat"])
    with st.chat_message("assistant"):
        st.write(answer)
    st.session_state["ai_chat"] += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    st.session_state["ai_chat"] = st.session_state["ai_chat"][-20:]

if st.session_state["ai_chat"] and st.button("Clear chat"):
    st.session_state["ai_chat"] = []
    st.rerun()
