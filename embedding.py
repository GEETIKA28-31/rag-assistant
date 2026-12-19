from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

result = client.models.embed_content(
    model="gemini-embedding-001",
    contents="Students need 75% attendance to write exams.",
)

vector = result.embeddings[0].values
print("Length of vector:", len(vector))
print("First 5 numbers:", vector[:5])