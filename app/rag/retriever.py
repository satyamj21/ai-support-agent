from pathlib import Path
from dotenv import load_dotenv

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_PATH = BASE_DIR / "chroma_db"

embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001", task_type="RETRIEVAL_QUERY"
)

vector_store = Chroma(
    collection_name="shopease_faq",
    embedding_function=embeddings,
    persist_directory=str(CHROMA_PATH),
)


def retrieve_documents(query: str, k: int = 3):
    results = vector_store.similarity_search(query=query, k=k)

    return results
