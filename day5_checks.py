"""
Day 5 checks. Run from the project root with the venv active.

    python day5_checks.py sample        # read 10 random chunks
    python day5_checks.py experiment    # chunk-size table for your notes
"""
import random
import sys

from ingest import load_all, build_chunks

ENDINGS = (".", "?", "!", ":", ";", ")", '"', "\u201d")


def sample(n=10):
    docs = load_all()
    chunks = build_chunks(docs, chunk_size=800, overlap=100, method="fixed")
    print(f"Total chunks: {len(chunks)}\n")
    for c in random.sample(chunks, n):
        print("=" * 70)
        print(f'{c["chunk_id"]}  |  {c["scheme_name"]}  |  {c["doc_type"]}')
        print("-" * 70)
        print(c["text"][:600])
    print("\nFor each chunk ask: readable? cut mid-sentence? junk (headers, footers, page numbers)?")


def experiment():
    docs = load_all()
    rows = []
    for method in ("fixed", "paragraph"):
        for size in (300, 800, 1500):
            overlap = size // 8
            chunks = build_chunks(docs, chunk_size=size, overlap=overlap, method=method)
            lengths = [len(c["text"]) for c in chunks]
            mid_sentence = sum(1 for c in chunks if not c["text"].rstrip().endswith(ENDINGS))
            rows.append((
                method, size, len(chunks),
                sum(lengths) // len(lengths), max(lengths),
                round(100 * mid_sentence / len(chunks)),
            ))

    print("| method | chunk_size | total chunks | avg length | max length | % ending mid-sentence |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]}% |")
    print("\nPaste this table into notes.md and add a 'what I noticed' line under it.")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "sample":
        sample()
    elif mode == "experiment":
        experiment()
    else:
        print("Usage: python day5_checks.py sample | experiment")
