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
