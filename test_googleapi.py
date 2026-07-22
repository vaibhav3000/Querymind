from google import genai
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(
    api_key=""
)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="hello"
)

print(response.text)