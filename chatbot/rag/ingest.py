"""
Offline ingestion pipeline.

Run this script to populate ChromaDB with school documents.
Run again whenever documents change.

Usage:
    python -m chatbot.rag.ingest
    python -m chatbot.rag.ingest --file chatbot/data/new_document.txt
"""

import sys
import os
import argparse
import chromadb

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from chatbot.rag.chunker import chunk_with_metadata

CHROMA_PATH = "./chroma_db"
COLLECTION_NAME = "school_docs"
DEFAULT_DATA_FILE = "chatbot/data/school_data.txt"


def get_client():
    """Always use persistent client for production."""
    return chromadb.PersistentClient(path=CHROMA_PATH)


def ingest_file(file_path: str, reset: bool = True) -> dict:
    """
    Load a file, chunk it, embed it, store in ChromaDB.
    
    Args:
        file_path: Path to the text document to ingest
        reset: If True, delete existing collection and rebuild from scratch.
               If False, add to existing collection.
    
    Why reset=True by default?
    When you update a document, you want fresh embeddings.
    Adding to an existing collection with changed content
    creates duplicates and inconsistencies.
    Rebuilding ensures the database always reflects current documents.
    
    Returns: dict with ingestion statistics
    """
    client = get_client()

    # Reset collection if requested
    if reset:
        try:
            client.delete_collection(name=COLLECTION_NAME)
            print(f"Deleted existing collection: '{COLLECTION_NAME}'")
        except Exception:
            pass  # Collection didn't exist — fine

    # Create collection with cosine similarity
    # Why cosine? Best for text similarity — measures angle between vectors,
    # not magnitude. Two documents can use different word counts but mean
    # the same thing — cosine handles this correctly.
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    # Load document
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Error: File not found: {file_path}")
        return {"success": False, "error": "File not found"}

    print(f"Loaded document: {file_path} ({len(text)} characters)")

    # Chunk with metadata
    chunks = chunk_with_metadata(text)
    print(f"Created {len(chunks)} chunks")

    if not chunks:
        print("Error: No chunks produced. Check document format.")
        return {"success": False, "error": "No chunks produced"}

    # Store in ChromaDB
    # Each document needs:
    # - documents: the text content (ChromaDB embeds this automatically)
    # - ids: unique string identifier for each chunk
    # - metadatas: dict of additional information
    collection.add(
        documents=[chunk["text"] for chunk in chunks],
        ids=[f"chunk_{i}" for i in range(len(chunks))],
        metadatas=[chunk["metadata"] for chunk in chunks]
    )

    stats = {
        "success": True,
        "file": file_path,
        "total_chunks": len(chunks),
        "collection": COLLECTION_NAME,
        "sections": [chunk["metadata"]["section_title"] for chunk in chunks]
    }

    print(f"\nIngestion complete:")
    print(f"  Collection: {COLLECTION_NAME}")
    print(f"  Chunks stored: {len(chunks)}")
    print(f"  Sections:")
    for section in stats["sections"]:
        print(f"    - {section}")

    return stats


def verify_ingestion():
    """
    Quick verification that ingestion worked.
    Tests a sample query and prints results.
    Use this after ingestion to confirm retrieval works.
    """
    client = get_client()

    try:
        collection = client.get_collection(name=COLLECTION_NAME)
    except Exception:
        print("Error: Collection not found. Run ingestion first.")
        return

    count = collection.count()
    print(f"\nVerification:")
    print(f"  Documents in collection: {count}")

    # Test query
    test_query = "Quels sont les horaires de l'école?"
    results = collection.query(
        query_texts=[test_query],
        n_results=2
    )

    print(f"\nTest query: '{test_query}'")
    for i, (doc, distance) in enumerate(zip(
        results["documents"][0],
        results["distances"][0]
    )):
        print(f"\n  Result {i+1} (distance: {distance:.4f}):")
        print(f"  {doc[:150]}...")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest school documents into ChromaDB")
    parser.add_argument("--file", default=DEFAULT_DATA_FILE, help="Path to document file")
    parser.add_argument("--no-reset", action="store_true", help="Don't reset existing collection")
    args = parser.parse_args()

    stats = ingest_file(args.file, reset=not args.no_reset)

    if stats["success"]:
        verify_ingestion()