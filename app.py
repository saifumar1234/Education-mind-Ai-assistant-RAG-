import os
import re
import streamlit as st
import pandas as pd

from agent import ask_edumind
from rag import create_vector_database


# Page Settings
st.set_page_config(
    page_title="EduMind AI",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 EduMind AI")
st.caption("Smart Education Assistant | SQL + RAG + LangGraph")


# Function to display SQL results
def display_answer(answer):

    if "### Database Results" in answer:

        parts = answer.split("### Database Results", 1)

        # Show generated SQL query
        st.markdown(parts[0])

        st.markdown("### Database Results")

        table_part = parts[1]

        # Extract table rows
        lines = [
            line.strip()
            for line in table_part.splitlines()
            if line.strip().startswith("|")
        ]

        # Remove separator row
        lines = [
            line for line in lines
            if not re.match(
                r"^\|[\s:-]+\|(?:[\s:-]+\|)+$",
                line
            )
        ]

        if lines:

            # Get column names
            headers = [
                cell.strip()
                for cell in lines[0].strip("|").split("|")
            ]

            # Get table data
            rows = []

            for line in lines[1:]:

                values = [
                    cell.strip()
                    for cell in line.strip("|").split("|")
                ]

                if len(values) == len(headers):
                    rows.append(values)

            df = pd.DataFrame(rows, columns=headers)

            # Convert numeric columns where possible
            for column in df.columns:
                numeric_values = pd.to_numeric(
                    df[column],
                    errors="coerce"
                )

                if numeric_values.notna().all():
                    df[column] = numeric_values

            # Interactive sortable table
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    column: st.column_config.Column(
                        label=column,
                        help=f"Click the {column} heading to sort."
                    )
                    for column in df.columns
                }
            )

            st.caption(f"Total Records: {len(df)}")

        else:
            st.info("No database records found.")

    else:
        # Display RAG or combined answer
        st.markdown(answer)


# Sidebar: PDF Upload
with st.sidebar:

    st.header("📚 Knowledge Base")

    uploaded_files = st.file_uploader(
        "Upload educational PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )

    if st.button("Index PDFs"):

        if uploaded_files:

            os.makedirs("data", exist_ok=True)

            for file in uploaded_files:

                file_path = os.path.join(
                    "data",
                    file.name
                )

                with open(file_path, "wb") as f:
                    f.write(file.getbuffer())

            with st.spinner("Indexing PDF documents..."):

                try:
                    create_vector_database()
                    st.success("PDFs indexed successfully!")

                except Exception as e:
                    st.error(f"Indexing Error: {e}")

        else:
            st.warning("Please upload at least one PDF.")


# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []


# Display Previous Messages
for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        if message["role"] == "assistant":
            display_answer(message["content"])
        else:
            st.markdown(message["content"])


# Chat Input
question = st.chat_input(
    "Ask about students, courses or educational notes..."
)


if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner("EduMind AI is thinking..."):

            try:

                answer = ask_edumind(question)

                display_answer(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as e:

                st.error(f"Error: {e}")