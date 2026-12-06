from dotenv import load_dotenv
from google import genai

load_dotenv()
istemci=genai.Client()

cevap=istemci.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Merhaba! kendini iki cümle ile tanıtır mısın?"
)

print(cevap.text)