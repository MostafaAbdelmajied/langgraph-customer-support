import os

import chromadb
from dotenv import load_dotenv
from openai import OpenAI


CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "support_docs"


def load_chroma():
    # Load the saved Chroma collection from disk.
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    return chroma_client.get_or_create_collection(name=COLLECTION_NAME)


def search_docs(query):
    # Search the top 3 most relevant chunks for the user query.
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file.")

    client = OpenAI()
    collection = load_chroma()

    if collection.count() == 0:
        return []

    embedding_response = client.embeddings.create(
        model="text-embedding-3-small",
        input=query,
    )
    query_embedding = embedding_response.data[0].embedding

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3,
        include=["documents", "metadatas", "distances"],
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    if not documents:
        return []

    formatted_results = []
    for document, metadata in zip(documents, metadatas):
        formatted_results.append(
            {
                "source": metadata.get("source", "unknown"),
                "content": document,
            }
        )

    return formatted_results


def generate_answer(query, docs=None):
    # Build a simple context prompt and ask the model to answer from it only.
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file.")

    if docs is None:
        docs = search_docs(query)

    if not docs:
        return "تم تحويل طلبك للدعم"

    context = "\n\n".join(
        [f'Source: {doc["source"]}\n{doc["content"]}' for doc in docs]
    )

    prompt = f"""Answer ONLY from this context.

Context:
{context}

Question:
{query}
"""

    client = OpenAI()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful customer support assistant. Keep answers short and clear.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    )

    return response.choices[0].message.content
