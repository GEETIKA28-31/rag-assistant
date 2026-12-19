from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()

context = """
Sunrise College Rules, Section 4: Attendance.
Students must maintain at least 75% attendance in each subject to be eligible
for end-semester exams. Students with 65% to 74% attendance may apply for
condonation with a medical certificate and a fee of Rs. 500. Students below 65%
are detained and must repeat the semester.
"""

question = "What happens if my attendance is 70%?"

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
print(response.text)