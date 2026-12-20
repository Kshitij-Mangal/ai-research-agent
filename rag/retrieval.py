
from rag.embeddings import generate_query_embedding
from repositories.retrieval_repository import search_similar_chunks


def retrieve_context(
    query: str,
    limit: int = 3,
    similarity_threshold: float = 0.65,
) -> str:
    """Retrieve relevant previous research using semantic similarity."""

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if limit <= 0:
        raise ValueError("Limit must be greater than zero.")

    if not 0 <= similarity_threshold <= 1:
        raise ValueError(
            "Similarity threshold must be between 0 and 1."
        )

    query_embedding = generate_query_embedding(query)

    results = search_similar_chunks(
        query_embedding=query_embedding,
        limit=limit,
    )

    relevant_results = [
        result
        for result in results
        if result["similarity"] >= similarity_threshold
    ]

    if not relevant_results:
        return "No relevant previous research found."

    context = []

    for index, result in enumerate(relevant_results, start=1):
        context.append(
            f"Source {index}:\n"
            f"Heading: {result['heading']}\n"
            f"Content: {result['content']}"
        )

    return "\n\n".join(context)
