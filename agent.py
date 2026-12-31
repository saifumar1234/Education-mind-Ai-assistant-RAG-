import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END

from sql import ask_database
from rag import ask_rag

load_dotenv()

# Groq AI Model
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=os.getenv("GROQ_API_KEY")
)


# Agent State
class AgentState(TypedDict):
    question: str
    route: str
    answer: str


# Step 1: Decide where to send the question
def router(state: AgentState):

    question = state["question"]

    prompt = f"""
    You are a question routing assistant.

    Decide which system should answer the question.

    SQL: Questions about students, student records,
    departments, semesters and courses.

    RAG: Questions about educational concepts,
    definitions and uploaded PDF documents.

    BOTH: Questions that need database information
    and educational PDF information together.

    Return only one word: SQL, RAG, or BOTH.

    Question: {question}
    """

    response = llm.invoke(prompt)

    route = response.content.strip().upper()

    if route not in ["SQL", "RAG", "BOTH"]:
        route = "RAG"

    return {"route": route}


# Step 2: SQL Node
def sql_node(state: AgentState):

    result = ask_database(state["question"])

    # Create table header
    table = "| " + " | ".join(result["columns"]) + " |\n"

    # Create separator
    table += "| " + " | ".join(["---"] * len(result["columns"])) + " |\n"

    # Add database rows
    for row in result["rows"]:
        table += "| " + " | ".join(str(value) for value in row) + " |\n"

    if not result["rows"]:
        table += "| " + " | ".join(["No records found"] + ["-"] * (len(result["columns"]) - 1)) + " |\n"

    answer = f"""
### Generated SQL Query

sql
{result['sql']}


### Database Results

{table}
"""

    return {"answer": answer}


# Step 3: RAG Node
def rag_node(state: AgentState):

    result = ask_rag(state["question"])

    return {"answer": result["answer"]}


# Step 4: Combined Node
def both_node(state: AgentState):

    sql_result = ask_database(state["question"])

    rag_result = ask_rag(state["question"])

    prompt = f"""
    Answer the student's question using both sources.

    Database Information:
    {sql_result}

    PDF Information:
    {rag_result['answer']}

    Student Question:
    {state['question']}

    Give one clear and combined answer.
    """

    response = llm.invoke(prompt)

    return {"answer": response.content}


# Step 5: Routing Decision
def route_decision(state: AgentState):

    return state["route"]


# Step 6: Build LangGraph
workflow = StateGraph(AgentState)

workflow.add_node("router", router)
workflow.add_node("sql_node", sql_node)
workflow.add_node("rag_node", rag_node)
workflow.add_node("both_node", both_node)

workflow.add_edge(START, "router")

workflow.add_conditional_edges(
    "router",
    route_decision,
    {
        "SQL": "sql_node",
        "RAG": "rag_node",
        "BOTH": "both_node"
    }
)

workflow.add_edge("sql_node", END)
workflow.add_edge("rag_node", END)
workflow.add_edge("both_node", END)

# Compile Agent
agent = workflow.compile()


# Main function
def ask_edumind(question):

    result = agent.invoke({
        "question": question,
        "route": "",
        "answer": ""
    })

    return result["answer"]