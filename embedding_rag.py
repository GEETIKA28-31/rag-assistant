from dotenv import load_dotenv
from google import genai
from google.genai import types
import numpy as np

load_dotenv()
client = genai.Client()

MODEL = "gemini-embedding-001"

def embed(texts):
    result = client.models.embed_content(model=MODEL, contents=texts)
    return [e.values for e in result.embeddings]

def cosine_similarity(a, b):
    a, b = np.array(a), np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

documents = [
    "Students must maintain at least 75% attendance to be eligible for exams.",
    "The library is open from 9 AM to 6 PM on weekdays.",
    "Hostel fees must be paid before the 10th of every month.",
    "Students with low attendance can apply for condonation with a medical certificate.",
    "The college canteen serves breakfast from 8 AM to 10 AM.",
    "Exam hall tickets are issued one week before the exams begin.",
    "The placement cell conducts mock interviews every Friday.",
    "Late fee of Rs. 100 per day applies if the exam fee is delayed.",
    "Wi-Fi is available in the library and computer labs.",
    "Students found cheating in exams are suspended for one semester.",
]

# 1. Embed all documents ONCE
doc_vectors = embed(documents)

def search(question, top_k=5):
    q_vector = embed([question])[0]
    scores = [cosine_similarity(q_vector, v) for v in doc_vectors]
    ranked = sorted(zip(scores, documents), reverse=True)
    return ranked[:top_k]
#def ask(question):
    top_chunks = search(question, top_k=5)
    context = "\n".join(doc for score, doc in top_chunks)
    prompt = f"""Answer using ONLY the context below.
If the answer is not in the context, say "I don't know based on the provided documents."

Context:
{context}

Question: {question}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.0),
    )
    return response.text, top_chunks

SCORE_THRESHOLD = 0.6   # adjust after you check your own numbers

def ask(question):
    top_chunks = search(question, top_k=3)

    # keep only chunks that are similar enough
    relevant = [(s, d) for s, d in top_chunks if s >= SCORE_THRESHOLD]

    if not relevant:
        return "I don't know based on the provided documents.", []

    context = "\n".join(doc for score, doc in relevant)
    prompt = f"""Answer using ONLY the context below.
If the answer is not in the context, say "I don't know based on the provided documents."

Context:
{context}

Question: {question}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.0),
    )
    return response.text, relevant

while True:
    q = input("\nAsk a question (or 'quit'): ")
    if q.lower() == "quit":
        break
    answer, sources = ask(q)
    print("\nAnswer:", answer)
    print("\nSources used:")
    for score, doc in sources:
        print(f"  {score:.3f}  {doc}")