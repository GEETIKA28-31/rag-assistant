from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()

context = """
(paste the Sunrise College text from Step 2 here, plus 3 or 4 more rules
you invent: library timings, exam fees, hostel rules, etc.)
"""

def ask(question: str) -> str:
    prompt = f"""Answer the question using ONLY the context below.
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
    return response.text

while True:
    q = input("\nAsk a question (or type 'quit'): ")
    if q.lower() == "quit":
        break
    print("\n" + ask(q))