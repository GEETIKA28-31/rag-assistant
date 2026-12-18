
from google.genai import types
from dotenv import load_dotenv
from google import genai

load_dotenv()  # loads GEMINI_API_KEY from .env

client = genai.Client()  # reads the key automatically

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="What does the 3rd paragraph of my college's rule book say?",
    config=types.GenerateContentConfig(
        system_instruction="You are a patient teacher. Explain like I'm a beginner.",
        temperature=0.2,
    ),
)

print(response.text)