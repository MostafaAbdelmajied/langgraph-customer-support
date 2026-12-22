import os
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI


DATA_DIR = Path("data")
CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "support_docs"


def load_documents():
    # Read all text and markdown files from the data folder.
    documents = []

    for file_path in DATA_DIR.glob("*"):
        if file_path.suffix not in [".txt", ".md"]:
            continue

        content = file_path.read_text(encoding="utf-8")
        documents.append(
            {
                "source": file_path.name,
                "content": content,
            }
        )

    return documents


def split_documents(documents):
    # Split long files into smaller chunks for better retrieval.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
    )

    chunks = []

    for document in documents:
        split_texts = splitter.split_text(document["content"])

        for index, text in enumerate(split_texts):
            chunks.append(
                {
                    "id": f'{document["source"]}-{index}',
                    "source": document["source"],
                    "text": text,
                }
            )

    return chunks


def create_embeddings(texts, client):
    # Generate OpenAI embeddings for all chunks.
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=texts,
    )
    return [item.embedding for item in response.data]


def save_to_chroma(chunks, embeddings):
    # Save chunk text, metadata, and embeddings into Chroma.
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)

    # Clear old records so re-running ingestion stays simple.
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    collection.add(
        ids=[chunk["id"] for chunk in chunks],
        documents=[chunk["text"] for chunk in chunks],
        metadatas=[{"source": chunk["source"]} for chunk in chunks],
        embeddings=embeddings,
    )


def main():
    # Load environment variables from .env.
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file.")

    client = OpenAI()
    documents = load_documents()
    chunks = split_documents(documents)
    embeddings = create_embeddings([chunk["text"] for chunk in chunks], client)
    save_to_chroma(chunks, embeddings)

    print(f"Ingestion complete. Saved {len(chunks)} chunks to {CHROMA_DIR}.")


if __name__ == "__main__":
    main()
