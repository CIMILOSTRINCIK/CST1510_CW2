"""
ai.py - Week 12: ask an AI model questions about your own data.

Groq (free tier) and OpenAI both use the `openai` library, so the code is the same.
Only the settings below change.
"""

from openai import OpenAI, OpenAIError

# ---- Settings ------------------------------------------------------------------
AI_PROVIDER = "groq"            # "groq" or "openai"
AI_SETTINGS = {
    "groq":   {"base_url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-20b"},
    "openai": {"base_url": None,                              "model": "gpt-4o-mini"},
}
MODEL = AI_SETTINGS[AI_PROVIDER]["model"]
# Model names change over time. If you get a "model not found" error, look at the
# provider's current model list and paste a current name into "model" above.

SYSTEM_PROMPT = (
    "You are a careful data assistant inside a small app. You are given a summary "
    "of the app's dataset. Answer using only that summary. If the summary does not "
    "contain the answer, say so instead of guessing. Keep answers short."
)


def build_data_summary(df):
    """Turn a DataFrame into a short piece of text the AI can read.

    We send a SUMMARY, not the whole table: it is cheaper and faster,
    and it keeps the rest of your data private.
    """
    df = df.drop(columns=["row_id"], errors="ignore")
    lines = [f"The dataset has {len(df)} rows and these columns: {', '.join(df.columns)}."]

    numbers = df.select_dtypes("number")
    if not numbers.empty:
        lines.append("Numeric columns (count, mean, min, max):")
        lines.append(numbers.describe().loc[["count", "mean", "min", "max"]].round(2).to_string())

    if "continent" in df:
        lines.append("Rows per continent:")
        lines.append(df["continent"].value_counts().to_string())

    if "country" in df and "cases" in df:
        lines.append("Five countries with the most cases:")
        lines.append(df[["country", "cases"]].nlargest(5, "cases").to_string(index=False))
    return "\n".join(lines)


def make_client(api_key):
    """Create the AI client for the provider chosen above."""
    settings = AI_SETTINGS[AI_PROVIDER]
    return OpenAI(api_key=api_key, base_url=settings["base_url"])


def ask_ai(question, df, api_key=None, history=None, client=None):
    """Ask one question about the data. Returns the answer as text.

    history: the earlier chat, a list of {"role": ..., "content": ...} dictionaries.
    client:  can be passed in for testing, so no real network call is made.
    """
    if client is None and not api_key:
        return "No API key found."

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "Data summary:\n" + build_data_summary(df)},
    ]
    messages += (history or [])[-6:]
    messages.append({"role": "user", "content": question})

    try:
        if client is None:
            client = make_client(api_key)
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_completion_tokens=500,
        )
    except OpenAIError:
        return "Could not reach the AI service. Check the API key and try again."
    return response.choices[0].message.content or "The AI returned no answer."
