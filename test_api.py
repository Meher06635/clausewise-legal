import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
api_key = os.environ.get("GROQ_API_KEY")
model = os.environ.get("GROQ_MODEL", "llama3-8b-8192")

if not api_key or api_key == "your_groq_api_key_here":
    print("Error: API key not set correctly in .env")
    exit(1)

client = Groq(api_key=api_key)

try:
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": "Hello, respond with 'Connection Successful!' if you receive this.",
            }
        ],
        model=model,
    )
    print(chat_completion.choices[0].message.content)
except Exception as e:
    print(f"Error connecting to Groq: {e}")
