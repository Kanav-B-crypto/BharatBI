"""BharatBI AI Assistant. Run with:  streamlit run app.py"""
import pandas as pd
import plotly.express as px
import streamlit as st

from src.ai.assistant import MAX_ROWS, Assistant

st.set_page_config(page_title="BharatBI Assistant", page_icon="📊", layout="wide")

EXAMPLES = [
    "Which product category generated the highest revenue?",
    "What was the total revenue in 2024?",
    "Which shipping method has the highest late delivery rate?",
    "How many customers are in each RFM segment?",
]


MAX_QUESTIONS = 20   # per visitor session, protects the free LLM quota on the public demo


@st.cache_resource(show_spinner="Connecting to the database and the AI model...")
def load_assistant():
    return Assistant()


def make_chart(df: pd.DataFrame):
    """Draw a chart only when the result has one label column and one number column."""
    if df.shape[1] != 2 or not 2 <= len(df) <= 40:
        return None
    label, value = df.columns
    if not pd.api.types.is_numeric_dtype(df[value]):
        return None
    looks_like_time = any(w in label.lower() for w in ("month", "date", "year", "week", "day"))
    if looks_like_time:
        chart = px.line(df.sort_values(label), x=label, y=value, markers=True)
    else:
        chart = px.bar(df, x=value, y=label, orientation="h")
        chart.update_yaxes(categoryorder="total ascending")
    chart.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=10))
    return chart


def show_answer(answer):
    if answer.explanation:
        st.markdown(answer.explanation)
    if answer.ok:
        chart = make_chart(answer.data)
        if chart is not None:
            st.plotly_chart(chart, width="stretch")
        st.dataframe(answer.data, width="stretch", hide_index=True)
        if answer.truncated:
            st.caption(f"Showing the first {MAX_ROWS} rows only.")
    else:
        st.error(f"Sorry, I couldn't answer that. Last problem: {answer.error}")
    with st.expander(f"SQL used ({len(answer.attempts)} attempt(s), {answer.seconds:.1f}s)"):
        st.code(answer.sql or "-- no SQL", language="sql")
        for number, (sql, result) in enumerate(answer.attempts[:-1], start=1):
            st.caption(f"Attempt {number} failed: {result}")


# ---------- page ----------
with st.sidebar:
    st.header("BharatBI")
    st.write("Ask questions about the e-commerce data in plain English.")
    st.caption("Data is synthetic (Kaggle), 2023 to 2025. Queries run through a read-only "
               "login, and only checked SELECT statements are executed.")
    st.subheader("Try asking")
    for example in EXAMPLES:
        if st.button(example, width="stretch"):
            st.session_state.pending = example
    if st.button("Clear chat", type="secondary"):
        st.session_state.history = []

st.title("📊 BharatBI AI Assistant")
st.session_state.setdefault("history", [])
st.session_state.setdefault("asked", 0)

for past in st.session_state.history:
    with st.chat_message("user"):
        st.write(past.question)
    with st.chat_message("assistant"):
        show_answer(past)

question = st.chat_input("e.g. What were the top 5 states by revenue in 2025?")
question = question or st.session_state.pop("pending", None)
if question and st.session_state.asked >= MAX_QUESTIONS:
    st.warning(f"This demo allows {MAX_QUESTIONS} questions per visit. "
               "Refresh the page later to ask more.")
elif question:
    st.session_state.asked += 1
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Writing and running SQL..."):
            answer = load_assistant().ask(question)
        show_answer(answer)
    st.session_state.history.append(answer)
