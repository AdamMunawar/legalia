"""Pipeline RAG (ChromaDB + LangChain + Google Gemini) untuk LEGALIA."""

from langchain_chroma import Chroma
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from src.config import (
    CHROMA_COLLECTION,
    CHROMA_DB_DIR,
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
    LLM_MODEL,
    RETRIEVER_TOP_K,
)
from src.prompts import SYSTEM_PROMPT


def get_llm() -> ChatGoogleGenerativeAI:
    """Inisialisasi model Google Gemini melalui LangChain."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY belum diatur di file .env")
    return ChatGoogleGenerativeAI(model=LLM_MODEL, google_api_key=GEMINI_API_KEY)


def get_vectorstore() -> Chroma | None:
    """Memuat ChromaDB lokal jika sudah di-index, atau mengembalikan None."""
    if not CHROMA_DB_DIR.exists() or not any(CHROMA_DB_DIR.iterdir()):
        return None

    embeddings = GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=GEMINI_API_KEY,
    )
    return Chroma(
        collection_name=CHROMA_COLLECTION,
        persist_directory=str(CHROMA_DB_DIR),
        embedding_function=embeddings,
    )


def retrieve_context(query: str, k: int = RETRIEVER_TOP_K) -> tuple[str, list[dict]]:
    """Mengambil potongan regulasi/panduan yang relevan beserta metadata sumbernya."""
    vectorstore = get_vectorstore()
    if vectorstore is None:
        return "", []

    docs = vectorstore.similarity_search(query, k=k)
    if not docs:
        return "", []

    context_blocks = []
    sources = []
    for idx, doc in enumerate(docs, start=1):
        meta = doc.metadata or {}
        source_label = meta.get("source_name") or meta.get("source") or f"Dokumen {idx}"
        context_blocks.append(f"[Sumber {idx}: {source_label}]\n{doc.page_content}")
        sources.append({"label": source_label, "metadata": meta})

    return "\n\n".join(context_blocks), sources


def generate_response(
    user_query: str,
    chat_history: list[BaseMessage],
    uploaded_doc_text: str = "",
) -> tuple[str, list[dict]]:
    """Menghasilkan jawaban LEGALIA dengan konteks RAG dan dokumen unggahan."""
    llm = get_llm()
    rag_context, sources = retrieve_context(user_query)

    system_parts = [SYSTEM_PROMPT]
    if rag_context:
        system_parts.append(f"KONTEKS KORPUS HUKUM (RAG):\n{rag_context}")
    else:
        system_parts.append(
            "CATATAN SISTEM: Basis pengetahuan RAG lokal belum terisi atau tidak "
            "menemukan dokumen yang cocok. Nyatakan hal ini secara jujur jika "
            "pengguna menanyakan pasal spesifik."
        )

    if uploaded_doc_text:
        system_parts.append(
            "DOKUMEN YANG DIUNGGAH PENGGUNA (untuk ditelaah):\n"
            f"{uploaded_doc_text[:15000]}"
        )

    messages: list[BaseMessage] = [SystemMessage(content="\n\n---\n\n".join(system_parts))]
    for msg in chat_history:
        if isinstance(msg, (HumanMessage, AIMessage)):
            messages.append(msg)
    messages.append(HumanMessage(content=user_query))

    response = llm.invoke(messages)
    return str(response.content), sources
