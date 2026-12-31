import os

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_groq import ChatGroq

load_dotenv()

# Project settings
DATA_FOLDER = "data"
CHROMA_FOLDER = "chroma_db"
COLLECTION_NAME = "edumind_collection"

# Groq AI model
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.3,
    api_key=os.getenv("GROQ_API_KEY")
)

# Embedding model
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# Step 1: Load educational PDFs
def load_pdfs():

    documents = []

    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)

    for file in os.listdir(DATA_FOLDER):

        if file.lower().endswith(".pdf"):

            file_path = os.path.join(DATA_FOLDER, file)

            loader = PyPDFLoader(file_path)

            documents.extend(loader.load())

    if not documents:
        raise ValueError("No PDF files found in data folder!")

    return documents


# Step 2: Split PDF text into chunks
def split_documents(documents):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(documents)

    return chunks


# Step 3: Create vector database
def create_vector_database():

    documents = load_pdfs()

    chunks = split_documents(documents)

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=CHROMA_FOLDER,
        collection_name=COLLECTION_NAME
    )

    return vectorstore


# Step 4: Retrieve relevant information and generate answer
def ask_rag(question):

    if not os.path.exists(CHROMA_FOLDER):
        raise ValueError("Vector database not found. Index PDFs first!")

    vectorstore = Chroma(
        persist_directory=CHROMA_FOLDER,
        embedding_function=embeddings,
        collection_name=COLLECTION_NAME
    )

    if vectorstore._collection.count() == 0:
        raise ValueError("No PDF data found. Index PDFs first!")

    retriever = vectorstore.as_retriever(
        search_kwargs={"k": 4}
    )

    relevant_docs = retriever.invoke(question)

    context = "\n\n".join(
        doc.page_content for doc in relevant_docs
    )

    prompt = f"""
    You are EduMind AI, an educational assistant.

    Answer the question using the provided context.

    If the answer is not available in the context,
    clearly say that the uploaded documents do not
    contain enough information.

    Context:
    {context}

    Student Question:
    {question}

    Answer:
    """

    response = llm.invoke(prompt)

    return {
        "answer": response.content,
        "sources": relevant_docs
    }
if __name__ == "__main__":
    print("Starting PDF indexing...")

    vectorstore = create_vector_database()

    print("PDF indexed successfully!")
    print("Total chunks:", vectorstore._collection.count())