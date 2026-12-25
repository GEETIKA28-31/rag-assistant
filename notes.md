# RAG Project Notes (Days 1-4)

Personal study notes for the `rag-assistant` project. Each section has the concept, what I built, and the interview questions it prepares me for.

---

## Day 1: Project setup

**What I did:** created the project folder, a virtual environment (`venv`) inside it, installed packages, set up Git, and pushed to GitHub.

**Key concepts**
- **Virtual environment:** an isolated set of Python packages for one project, so versions from different projects never clash. Created with `python -m venv venv`, activated every time I open a new terminal.
- **`requirements.txt`:** a list of installed packages and versions (`pip freeze > requirements.txt`) so anyone can recreate the environment with `pip install -r requirements.txt`.
- **`.gitignore`:** tells Git which files to never track. Mine blocks `venv/` (huge and reproducible), `.env` (secrets) and `__pycache__/`.
- **Secrets management:** API keys go in a `.env` file loaded with `python-dotenv`, never in code and never in Git.

**Interview questions**
- *Why use a virtual environment?* To isolate dependencies per project and avoid version conflicts, and to make the project reproducible.
- *How do you keep API keys safe?* Environment variables or a `.env` file excluded from version control; in production, a secrets manager. If a key leaks, rotate it immediately.
- *What's in your `.gitignore` and why?* `venv/`, `.env`, `__pycache__/`: dependencies can be reinstalled, and secrets must never be committed.

---

## Day 2: Calling an LLM from code

**What I did:** sent my first prompt to Gemini with the `google-genai` library and printed the answer. Experimented with system instructions and temperature.

**Key concepts**
- **LLM API call:** my code sends a prompt over HTTP (via the SDK) and gets generated text back.
- **Prompt:** the input text. **System instruction:** sets the model's role and rules for the whole interaction (e.g. "answer only from the context").
- **Temperature:** controls randomness. Low (0 to 0.2) gives consistent, predictable answers (good for factual RAG). High gives more varied, creative output.
- **Tokens:** the chunks of text a model reads and writes. Pricing, speed and limits are measured in tokens.
- **Context window:** the maximum number of tokens a model can take in one request (prompt plus answer).
- **Hallucination:** the model produces confident but wrong or invented answers, especially about information it was never given.

**Interview questions**
- *What does temperature do, and what would you set for a factual Q&A system?* It controls randomness in token selection; I'd use a low value like 0 to 0.2 for consistency.
- *What is a system prompt?* Instructions that set behaviour and constraints for the model, kept separate from the user's question.
- *What is hallucination and how can you reduce it?* Fabricated answers. Reduce it by grounding the model in retrieved context, instructing it to say "I don't know," using low temperature, and checking retrieval quality.
- *What is a context window and why does it matter?* The token limit per request. It matters because you can't paste unlimited documents into a prompt, which is why retrieval is needed.

---

## Day 3: RAG by hand

**What I did:** pasted a block of text into the prompt myself and told the model to answer using only that text. Tested questions with and without the "use ONLY the context" instruction. Wrapped it into an `ask()` function.

**Key concepts**
- **RAG (Retrieval-Augmented Generation):** retrieve relevant text from my own documents, add it to the prompt, then let the LLM generate an answer from it. It's an open-book exam instead of answering from memory.
- **Grounding:** forcing answers to come from supplied context rather than the model's memory.
- **Prompt template:** three parts: instructions, context, question. This template is the heart of every RAG system.
- **Refusal behaviour:** instructing the model to say "I don't know" when the context lacks the answer.
- **Why not paste the whole document every time:** it exceeds the context window for big documents, costs more (more tokens), is slower, and irrelevant text distracts the model and hurts accuracy.

**Interview questions**
- *What is RAG and why use it?* It gives an LLM access to private or up-to-date knowledge without retraining, and reduces hallucination by grounding answers in retrieved sources.
- *RAG vs fine-tuning?* RAG injects knowledge at query time (easy to update, shows sources). Fine-tuning changes the model's weights (better for style, format, or behaviour, not ideal for frequently changing facts).
- *Why not just put the entire document in the prompt?* Context limits, cost, latency, and noise reduce quality. Retrieval sends only the relevant parts.
- *How do you stop a RAG system from making things up?* Grounding instruction, "I don't know" fallback, low temperature, a similarity threshold, and showing sources.

---

## Day 4: Embeddings and semantic search

**What I did:** converted text to embeddings with `gemini-embedding-001`, wrote cosine similarity with numpy, built a mini semantic search over 10 sentences, and combined it with Day 3's generation to make a full (small) RAG pipeline. Added a similarity threshold so irrelevant questions are refused.

**Key concepts**
- **Embedding:** a vector (list of numbers) representing the *meaning* of text. Similar meanings give vectors that point in similar directions.
- **Embedding model vs chat model:** separate models. The embedding model outputs vectors, the chat model generates text.
- **Cosine similarity:** measures the angle between two vectors: `dot(a, b) / (|a| * |b|)`. Higher means more similar in meaning. It ignores vector length and compares direction.
- **Semantic search vs keyword search:** keyword search needs matching words. Semantic search matches meaning, so "missed too many classes" finds "attendance" rules even with no shared words.
- **Retrieval pipeline:**
  1. Embed all documents once (offline).
  2. Embed the user's question.
  3. Score the question against every document vector.
  4. Take the top-k most similar chunks.
  5. Put them in the prompt and generate.
- **top_k:** how many chunks to retrieve. Too small can miss part of the answer. Too large adds irrelevant text. It's a tuning knob.
- **Similarity threshold:** a minimum score. If no chunk passes it, refuse without calling the LLM. Scores aren't universal: this model gives unrelated text a baseline around 0.5, so the threshold must be tuned on my own examples (relevant questions scored clearly higher and stood out from the rest, while irrelevant ones had a tight cluster of similar low scores).
- **Search always returns something:** ranking by similarity returns the closest chunks even if none are truly relevant. That's why guardrails (threshold plus prompt instruction) are needed.

**Interview questions**
- *What is an embedding?* A numeric vector representing the meaning of text, produced by an embedding model, where semantically similar texts are close together.
- *How does semantic search work?* Embed the documents and the query, compute similarity (usually cosine), and return the highest-scoring documents.
- *Why cosine similarity instead of Euclidean distance?* Cosine compares direction (meaning) regardless of vector magnitude. With normalized embeddings they give equivalent rankings.
- *Why can semantic search beat keyword search, and when might keyword search be better?* Semantic search handles synonyms and paraphrases. Keyword search is better for exact terms like IDs, names, or codes. Production systems often combine both (hybrid search).
- *How do you decide top_k?* Test different values on an evaluation set and balance missing information (too low) against noise and cost (too high).
- *How did you stop it answering irrelevant questions?* A similarity threshold (refuse if no chunk is above it) plus a prompt instruction to say "I don't know." I tuned the threshold by comparing scores of relevant and irrelevant questions.
- *Why embed documents once and not on every query?* Embedding is a costly API call. Documents change rarely, so store the vectors (in a vector database later) and only embed the query at runtime.
- *What are the limits of your current approach?* It compares the question against every vector (fine for 10 sentences, too slow at scale, so I'll need a vector database), it doesn't chunk real documents yet, and the threshold was tuned by hand rather than on a proper evaluation set.

---

## The pipeline so far (one picture)

```
OFFLINE (once)
documents -> split into chunks -> embedding model -> vectors (stored)

ONLINE (every question)
question -> embedding model -> query vector
         -> cosine similarity vs stored vectors -> top-k chunks
         -> filter by similarity threshold
         -> prompt = instructions + chunks + question
         -> LLM (temperature ~0) -> answer + sources
```

## 30-second explanation of my project (practise saying this)

> "I'm building a RAG assistant in Python. Documents are split into chunks and embedded with Gemini's embedding model. For each question I embed the query, retrieve the most similar chunks using cosine similarity, filter out weak matches with a tuned threshold, and pass the rest to the LLM with an instruction to answer only from that context. If nothing relevant is found, it says it doesn't know, which reduces hallucination. Next I'm adding real document ingestion and chunking, a FastAPI backend, a frontend, and an evaluation set to measure retrieval accuracy."

## Things I should be able to explain without notes

- [ ] What RAG is and the two phases (offline indexing, online querying)
- [ ] What an embedding is and what cosine similarity measures
- [ ] Why the model hallucinated and how grounding fixes it
- [ ] What temperature, top_k, and the similarity threshold each control
- [ ] Why I use a venv, `.env`, and `.gitignore`

## Questions I still can't answer yet (update as I learn)

- How should documents be chunked, and how do chunk size and overlap affect results?
- What is a vector database and when do I need one?
- How do I measure whether my RAG system is actually good?
- What are hybrid search and reranking?


Day 5: Real documents, cleaning and chunking

What I did: loaded 5 Indian government scheme PDFs (263 pages): PMFBY (original 2016 plus the revised 2020 operational guidelines), PM-KISAN, PM Kisan Maan Dhan Yojana, and the RBI Kisan Credit Card directions. I attached metadata to every page, cleaned the text, split it into 1030 chunks (average length about 650 characters), and saved them to data/chunks.json.

Key concepts

Chunking: splitting long documents into small pieces so each embedding represents one focused idea, and retrieval returns the relevant paragraph instead of a whole PDF. A 140-page document embedded as one vector would just be a blurry average.
Chunk size trade-off: small chunks are precise but lose context (a chunk saying "it" or "this scheme" with no clue what it refers to). Large chunks keep context but mix several topics, which dilutes the embedding and sends more noise to the LLM.
Overlap: consecutive chunks share some text, so a sentence near a boundary still appears whole in at least one chunk.
Fixed-size vs paragraph chunking: fixed-size is simple but cuts blindly. Paragraph-aware follows natural boundaries but depends on how the PDF's text is structured. My PDFs put a line break after almost every line, so paragraph structure was weak. I ended up with a fixed-size chunker that ends each chunk at the best natural boundary (paragraph break, sentence end, line break, then space).
Metadata: every chunk carries scheme name, document type (original or amendment), issue date, source file, and page. This allows citations ("PMFBY, page 12") and is what makes "newer amendments override older rules" possible later.
Metadata header: a short header (scheme, type, date, page) added to the text that gets embedded, so a chunk makes sense on its own and a question mentioning the scheme name matches the right chunks.

Experiment results
**Experiment results** (overlap = chunk size / 8)

| method | chunk_size | total chunks | avg length | max length | % ending mid-sentence |
|---|---|---|---|---|---|
| fixed | 300 | 2676 | 251 | 299 | 48% |
| fixed | 800 | 1030 | 652 | 799 | 33% |
| fixed | 1500 | 589 | 1122 | 1500 | 31% |
| paragraph | 300 | 3510 | 248 | 300 | 45% |
| paragraph | 800 | 1061 | 621 | 799 | 33% |
| paragraph | 1500 | 595 | 1049 | 1500 | 31% |

What I noticed:
- Smaller chunk sizes produced many more chunks: size 300 gave 2676 chunks and size 1500 gave 589. More chunks also means more embedding calls and more storage, which matters under API rate limits.
- Larger chunks ended mid-sentence less often (48% at 300, 33% at 800, 31% at 1500), but the gain from 800 to 1500 was small while chunks became almost twice as long, so they are more likely to mix unrelated clauses.
- Paragraph chunking gave no real benefit on these PDFs. At size 800 both methods ended mid-sentence 33% of the time, and paragraph produced slightly more, shorter chunks (1061 vs 1030). The PDFs break the line after nearly every line, so there is little real paragraph structure to follow.
- Part of the mid-sentence rate comes from page boundaries: chunks never span pages, so the last chunk of each of the 263 pages often ends where the page ends. Merging pages before chunking is a possible improvement.
- My choice for now: fixed method, chunk size 800, overlap 100, because it balances precision and context, produces a manageable number of chunks (1030), and was as good as paragraph chunking. I'll tune this properly using evaluation scores in Week 6.

Real-world PDF problems I hit and how I fixed them

Blank-line junk: the extracted text had a space between every pair of newlines, so my "collapse blank lines" rule never matched. Fixed by removing spaces around line breaks first.
Ligatures: "Effective" came out with a ﬀ character. Fixed with Unicode NFKC normalization.
Table of contents: dotted lines (.........  2) created noisy chunks. Removed the dots and filtered chunks that are mostly non-letters.
Garbled Hindi header in the RBI document. Left alone, since the English text is correct. Hindi/Telugu support is a later extra.
Missing letters (Effecve) on one cover page: I compared a second extractor (PyMuPDF) using a count of the letter pair "tion" (2511 vs 2512), saw no real difference, and kept pypdf. The problem is in the PDF itself.
Mid-word cuts: my first chunker split text at an exact character count, even inside words. Fixed by cutting at paragraph, sentence, line, or space boundaries, with overlap that starts at a word.
Repeated headers and footers: the revised PMFBY repeated its website and title on every page (570 lines removed). Fixed by deleting lines that repeat on at least 30% of a file's pages, ignoring digits so page numbers count as repeats.

Known weakness: tables. PDF text extraction destroys table layout, so some tables in the revised PMFBY (cut-off dates, penalty points) became one cell per line and are hard to retrieve correctly. I'm not fixing this yet. I'll find out whether it matters by checking whether my test questions fall on those tables. Options if so: a layout-aware parser, converting tables to markdown, or typing the key table into a text file by hand.

Other limitations: chunks never span pages, so a rule that continues onto the next page is split in two. The revised PMFBY is about 140 pages, so it will dominate retrieval for general crop insurance questions.

Interview questions

How did you chunk your documents and why? Fixed-size chunks of about 800 characters with overlap, ending at natural boundaries, chosen after comparing sizes and methods on my own documents. I'll refine the size using evaluation scores.
What happens if chunks are too small or too large? Too small loses context and can't answer on its own. Too large mixes topics, dilutes the embedding, and adds noise and cost.
What is chunk overlap for? So information near a boundary isn't lost or cut out of context.
Why store metadata with each chunk? For citations (scheme and page), for filtering, and for recency rules so amendments can take priority over older documents.
What problems did you hit with PDF extraction? Blank-line junk, ligatures, table-of-contents noise, garbled non-English text, repeated headers and footers, mid-word cuts, and tables losing their layout.
How would you handle tables, scanned PDFs, or other languages? Tables: layout-aware parser or converting to markdown. Scanned PDFs: OCR. Other languages: check extraction quality and use a multilingual embedding model.
How will you make sure newer amendments override older rules? Each chunk has doc_type and issue_date. I'll show dates in the context, tell the LLM to prefer the most recent source and mention the change, and later add recency-aware ranking. I'll test it with questions where the original and the amendment disagree.