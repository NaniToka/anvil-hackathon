import os
from google import genai
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
for m in client.models.list():
    print(m.name)
