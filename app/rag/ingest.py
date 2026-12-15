from pathlib import Path
from dotenv import load_dotenv

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]

FAQ_PATH = BASE_DIR / "data" / "faq.md"
CHROMA_PATH = BASE_DIR / "chroma_db"


def ingest_documents():
    text = FAQ_PATH.read_text(encoding="utf-8")

    document = Document(page_content=text, metadata={"source": "faq.md"})

    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)

    chunks = splitter.split_documents([document])

    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001", task_type="RETRIEVAL_DOCUMENT"
    )

    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="shopease_faq",
        persist_directory=str(CHROMA_PATH),
    )

    print(f"Successfully indexed {len(chunks)} chunks!")

    return vector_store


if __name__ == "__main__":
    ingest_documents()
