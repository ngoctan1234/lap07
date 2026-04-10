from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.

    Retrieval-augmented generation (RAG) pattern:
        1. Retrieve top-k relevant chunks from the store.
        2. Build a prompt with the chunks as context.
        3. Call the LLM to generate an answer.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        # TODO: store references to store and llm_fn
        self.store = store
        self.llm_fn = llm_fn
        pass

    def answer(self, question: str, top_k: int = 3) -> str:
        """Retrieve chunks and generate an answer using RAG pattern."""
        # Retrieve top-k similar chunks
        results = self.store.search(question, top_k=top_k)
        context_chunks = [item["content"] for item in results]

        # Build context from chunks
        context = "\n\n".join(
            f"[Chunk {i+1}]\n{chunk}" for i, chunk in enumerate(context_chunks)
        )

        # Build prompt with question and context
        prompt = f"""Use the context below to answer the question. If the context is insufficient, say so explicitly.

Context:
{context}

Question: {question}

Answer:"""

        # Call LLM and return answer
        answer = self.llm_fn(prompt)
        return answer
