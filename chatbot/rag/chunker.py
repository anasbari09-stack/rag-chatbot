from typing import List


def chunk_by_section(text: str, separator: str = "---") -> List[str]:
    """
    Split document by explicit separator into sections.
    
    Best for: structured documents you control the format of.
    Each section becomes one independently retrievable unit.
    
    Why explicit separators instead of automatic chunking?
    Automatic chunking (by character count) splits mid-sentence,
    mid-paragraph, or mid-thought. You lose coherence.
    Explicit separators give you control over what belongs together.
    """
    chunks = [section.strip() for section in text.split(separator)]
    chunks = [chunk for chunk in chunks if chunk]  # remove empty strings
    return chunks


def chunk_by_size(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Split by character count with overlap.
    
    Best for: dense documents without clear structure (PDFs, reports).
    
    Why overlap?
    If a key sentence falls at the boundary between two chunks,
    both chunks contain it partially. Without overlap, that sentence
    loses context in both chunks. Overlap ensures boundary content
    appears fully in at least one chunk.
    
    When your professor gives you real school documents (likely PDFs),
    you may need this approach.
    """
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        if chunk.strip():
            chunks.append(chunk.strip())
        
        # Move forward by chunk_size minus overlap
        # This creates the overlapping window
        start += chunk_size - overlap

    return chunks


def chunk_with_metadata(text: str, separator: str = "---") -> List[dict]:
    """
    Chunks with metadata attached.
    
    Why metadata?
    In production, metadata enables filtering and debugging.
    Example: filter chunks by document source, section type, or date.
    Also helps you debug retrieval — you can see which section was returned.
    
    Real production usage:
    - "Only search in policy documents, not product descriptions"
    - "Only search documents updated in the last 30 days"
    """
    raw_chunks = chunk_by_section(text, separator)
    result = []

    for i, chunk in enumerate(raw_chunks):
        # Extract section title from the first line
        lines = chunk.split('\n')
        title = lines[0].strip() if lines else f"Section {i}"

        result.append({
            "text": chunk,
            "metadata": {
                "section_title": title,
                "chunk_index": i,
                "char_count": len(chunk),
                "source": "school_data.txt"
            }
        })

    return result


if __name__ == "__main__":
    # Quick test — run: python -m chatbot.rag.chunker
    with open("chatbot/data/school_data.txt", "r", encoding="utf-8") as f:
        text = f.read()

    chunks = chunk_by_section(text)
    print(f"Total chunks: {len(chunks)}\n")

    for i, chunk in enumerate(chunks):
        title = chunk.split('\n')[0]
        print(f"Chunk {i}: '{title}' ({len(chunk)} chars)")