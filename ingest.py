import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

RAW_FOLDER = "data/raw"
METADATA_PATH = "data/metadata.json"
CHUNKS_PATH = "data/chunks.json"


# ---------- 1. Metadata ----------

def load_metadata(path=METADATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_metadata(metadata):
    required = ["scheme_name", "doc_type", "issue_date", "source_url"]
    for filename, meta in metadata.items():
        for field in required:
            if field not in meta or "FILL" in str(meta[field]):
                raise ValueError(f"{filename}: '{field}' is not filled in")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["issue_date"]):
            raise ValueError(f"{filename}: issue_date must look like 2019-02-24")
        if meta["doc_type"] not in ("original", "amendment"):
            raise ValueError(f"{filename}: doc_type must be 'original' or 'amendment'")


# ---------- 2. Loading documents ----------

def load_pdf(path: Path):
    reader = PdfReader(path)
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"text": text, "source": path.name, "page": page_number})
    return pages


def load_txt(path: Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    return [{"text": text, "source": path.name, "page": 1}]


def load_all(folder=RAW_FOLDER):
    metadata = load_metadata()
    validate_metadata(metadata)

    documents = []
    for path in sorted(Path(folder).iterdir()):
        if path.name not in metadata:
            print(f"WARNING: no metadata for {path.name}, skipping")
            continue
        meta = metadata[path.name]

        if path.suffix.lower() == ".pdf":
            pages = load_pdf(path)
        elif path.suffix.lower() == ".txt":
            pages = load_txt(path)
        else:
            continue

        for page in pages:
            page.update(meta)  # adds scheme_name, doc_type, issue_date, source_url
        documents.extend(pages)

    return remove_repeated_lines(documents)


# ---------- 3. Cleaning ----------

def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)             # ligatures like ﬀ -> ff
    text = text.replace("\x00", "").replace("\ufffd", "")  # junk characters
    text = re.sub(r"\.{4,}", " ", text)                    # dotted lines in table of contents
    text = re.sub(r"[ \t]+", " ", text)                    # collapse repeated spaces
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)           # remove spaces around line breaks
    text = re.sub(r"\n{3,}", "\n\n", text)                 # collapse many blank lines
    return text.strip()


def normalize_line(line: str) -> str:
    """Lowercase and replace digits, so 'Guidelines 83' and 'Guidelines 84' match."""
    return re.sub(r"\d+", "#", line.strip().lower())


def remove_repeated_lines(pages, min_share=0.3, min_pages=5):
    """Drop headers/footers/page numbers that repeat on many pages of the same file."""
    by_source = {}
    for p in pages:
        by_source.setdefault(p["source"], []).append(p)

    for source, source_pages in by_source.items():
        if len(source_pages) < min_pages:
            continue
        counts = Counter()
        for p in source_pages:
            lines = {normalize_line(l) for l in p["text"].split("\n") if l.strip()}
            counts.update(lines)
        threshold = min_share * len(source_pages)
        repeated = {line for line, c in counts.items() if c >= threshold and line}

        removed = 0
        for p in source_pages:
            kept = []
            for l in p["text"].split("\n"):
                if normalize_line(l) in repeated:
                    removed += 1
                else:
                    kept.append(l)
            p["text"] = "\n".join(kept)
        print(f"{source}: removed {removed} repeated header/footer lines "
              f"({len(repeated)} distinct patterns)")
    return pages


def looks_like_junk(piece: str) -> bool:
    letters = sum(ch.isalpha() for ch in piece)
    return letters / max(len(piece), 1) < 0.4


# ---------- 4. Chunking ----------

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100):
    """Fixed-size chunks with overlap that never cut inside a word.

    Each chunk ends at the best boundary found in the last part of the window:
    paragraph break, then sentence end, then line break, then space.
    """
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            window_start = start + int(chunk_size * 0.6)
            for sep in ("\n\n", ". ", "\n", " "):
                idx = text.rfind(sep, window_start, end)
                if idx != -1:
                    end = idx + len(sep)
                    break
        chunks.append(text[start:end])
        if end >= n:
            break
        # next chunk starts `overlap` characters back, moved forward to a word start
        next_start = end - overlap
        space = text.find(" ", next_start, end)
        start = space + 1 if space != -1 else end
    return chunks


def chunk_by_paragraph(text: str, max_chars: int = 800):
    """Pack whole paragraphs into chunks. Falls back to fixed-size for huge paragraphs."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(para) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(chunk_text(para, max_chars, overlap=100))
        elif len(current) + len(para) + 2 <= max_chars:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            current = para
    if current:
        chunks.append(current)
    return chunks


def build_chunks(documents, chunk_size=800, overlap=100, method="fixed"):
    all_chunks = []
    for doc in documents:
        text = clean_text(doc["text"])
        if method == "paragraph":
            pieces = chunk_by_paragraph(text, chunk_size)
        else:
            pieces = chunk_text(text, chunk_size, overlap)

        for i, piece in enumerate(pieces):
            piece = piece.strip()
            if len(piece) < 80 or looks_like_junk(piece):   # skip tiny/junk chunks
                continue
            all_chunks.append({
                "text": piece,
                "source": doc["source"],
                "page": doc["page"],
                "scheme_name": doc["scheme_name"],
                "doc_type": doc["doc_type"],
                "issue_date": doc["issue_date"],
                "source_url": doc["source_url"],
                "chunk_id": f'{doc["source"]}-p{doc["page"]}-c{i}',
            })
    return all_chunks


def with_header(chunk):
    """Text that will be embedded on Day 6: metadata header + chunk text."""
    return (
        f'[{chunk["scheme_name"]} | {chunk["doc_type"]} | '
        f'issued {chunk["issue_date"]} | page {chunk["page"]}]\n'
        f'{chunk["text"]}'
    )


# ---------- 5. Run ----------

if __name__ == "__main__":
    docs = load_all()
    print("\nPages loaded:", len(docs))

    chunks = build_chunks(docs, chunk_size=800, overlap=100, method="fixed")
    print("Total chunks:", len(chunks))
    print("Average length:", sum(len(c["text"]) for c in chunks) // len(chunks))

    seen = set()
    for c in chunks:
        if c["source"] not in seen:
            seen.add(c["source"])
            print("\n---", c["chunk_id"])
            print(with_header(c)[:600])

    Path("data").mkdir(exist_ok=True)
    with open(CHUNKS_PATH, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    print("\nSaved", len(chunks), "chunks to", CHUNKS_PATH)
