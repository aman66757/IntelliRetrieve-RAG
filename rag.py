from uuid import uuid4
from dotenv import load_dotenv
from pathlib import Path
import os
import streamlit as st

# ---------------- LANGCHAIN IMPORTS ----------------

from langchain_classic.chains import RetrievalQAWithSourcesChain
from langchain_community.document_loaders import UnstructuredURLLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings


# ---------------- ENVIRONMENT CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent

ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH)


# ---------------- CONSTANTS ----------------

CHUNK_SIZE = 1000

CHUNK_OVERLAP = 150

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

VECTORSTORE_DIR = BASE_DIR / "resources" / "vectorstore"

COLLECTION_NAME = "real_estate"


# ---------------- GLOBAL VARIABLES ----------------

llm = None

vector_store = None


# ---------------- INITIALIZE COMPONENTS ----------------

def initialize_components():

    global llm, vector_store

    # Get Groq API key from environment or Streamlit Secrets

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:

        try:
            api_key = st.secrets["GROQ_API_KEY"]

        except Exception:
            api_key = None

    if not api_key:

        raise ValueError(
            "GROQ_API_KEY not found. "
            "Check your .env file or Streamlit Cloud Secrets."
        )

    os.environ["GROQ_API_KEY"] = api_key

    # Initialize Groq LLM

    if llm is None:

        llm = ChatGroq(
            model="openai/gpt-oss-120b",
            temperature=0.2,
            max_tokens=700
        )

    # Initialize ChromaDB and embeddings

    if vector_store is None:

        VECTORSTORE_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        embedding_function = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL
        )

        vector_store = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embedding_function,
            persist_directory=str(VECTORSTORE_DIR)
        )


# ---------------- VALIDATE WEBSITE CONTENT ----------------

def is_valid_content(content):

    """
    Check whether extracted webpage content
    contains meaningful text.
    """

    if not content:

        return False

    content = content.strip()

    if len(content) < 100:

        return False

    # Detect common access restriction messages

    blocked_phrases = [
        "access denied",
        "403 forbidden",
        "captcha verification",
        "verify you are human",
        "robot check",
        "enable javascript to continue"
    ]

    content_lower = content.lower()

    if any(
        phrase in content_lower
        for phrase in blocked_phrases
    ):

        return False

    return True


# ---------------- PROCESS URLS ----------------

def process_urls(urls):

    """
    Load website content, validate extracted text,
    split content into chunks, generate embeddings
    and store documents in ChromaDB.
    """

    if not urls:

        raise ValueError(
            "Please provide at least one website URL."
        )

    yield "Initializing components..."

    initialize_components()

    # Validate URL format

    for url in urls:

        if not url.startswith(("http://", "https://")):

            raise ValueError(
                f"Invalid URL: {url}"
            )

    # Load website content

    yield "Loading webpage data..."

    try:

        loader = UnstructuredURLLoader(
            urls=urls,
            continue_on_failure=False,
            strategy="fast",
            mode="single"
        )

        data = loader.load()

        print("Total documents loaded:", len(data))

    except Exception as e:

        print("\nWEBPAGE EXTRACTION ERROR:")
        print(repr(e))

        raise RuntimeError(
            f"Website extraction failed: {str(e)}"
        )

    if not data:

        raise RuntimeError(
            "No webpage documents were returned. "
            "Check the URL and website accessibility."
        )

    yield f"Loaded {len(data)} webpage document(s)."

    # Validate extracted documents

    yield "Validating extracted webpage content..."

    valid_documents = []

    for document in data:

        content = document.page_content.strip()

        source = document.metadata.get(
            "source",
            "Unknown source"
        )

        print("\n------------------------------")

        print("Source:", source)

        print("Extracted characters:", len(content))

        print("Content preview:")

        print(content[:500])

        if is_valid_content(content):

            valid_documents.append(document)

            print("Status: Valid content")

        else:

            print("Status: Insufficient or blocked content")

    if not valid_documents:

        raise RuntimeError(
            "No meaningful webpage content was extracted. "
            "The websites may block automated requests. "
            "Try publicly accessible article URLs."
        )

    yield (
        f"Successfully validated "
        f"{len(valid_documents)} webpage(s)."
    )

    # Split documents into chunks

    yield "Splitting webpage content into chunks..."

    text_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ".", " "],
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    docs = text_splitter.split_documents(
        valid_documents
    )

    if not docs:

        raise RuntimeError(
            "No text chunks were generated."
        )

    yield f"Generated {len(docs)} text chunks."

    # Generate unique document IDs

    yield "Generating document IDs..."

    uuids = [
        str(uuid4())
        for _ in range(len(docs))
    ]

    # Reset database only after successful extraction

    yield "Resetting vector database..."

    vector_store.reset_collection()

    # Store documents in ChromaDB

    yield "Adding documents to ChromaDB..."

    vector_store.add_documents(
        documents=docs,
        ids=uuids
    )

    yield "Documents successfully stored in ChromaDB!"

    yield "URL processing completed successfully!"


# ---------------- GENERATE ANSWER ----------------

def generate_answer(query):

    """
    Retrieve relevant documents from ChromaDB
    and generate answers using Groq LLM.
    """

    if not query or not query.strip():

        raise ValueError(
            "Please enter a valid question."
        )

    # Initialize components

    initialize_components()

    # Check vector database

    document_count = vector_store._collection.count()

    if document_count == 0:

        raise RuntimeError(
            "Vector database is empty. "
            "Please process website URLs first."
        )

    # Create retriever

    retriever = vector_store.as_retriever(
        search_kwargs={
            "k": 4
        }
    )

    # Create Retrieval QA chain

    chain = RetrievalQAWithSourcesChain.from_llm(
        llm=llm,
        retriever=retriever
    )

    try:

        # Generate answer

        result = chain.invoke(
            {
                "question": query.strip()
            },
            return_only_outputs=True
        )

        # Extract answer and sources

        answer = result.get("answer") or "No answer generated."

        sources = result.get("sources") or ""

        return answer, sources

    except Exception as e:

        print("\nANSWER GENERATION ERROR:")
        print(repr(e))

        raise RuntimeError(
            f"Unable to generate answer: {str(e)}"
        )


# ---------------- MAIN EXECUTION ----------------

if __name__ == "__main__":

    print("IntelliRetrieve RAG System")

    print("------------------------------")

    try:

        initialize_components()

        print("Groq LLM initialized successfully.")

        print("HuggingFace embeddings initialized successfully.")

        print("ChromaDB initialized successfully.")

        print("\nSystem is ready!")

    except Exception as e:

        print("Initialization Error:", str(e))