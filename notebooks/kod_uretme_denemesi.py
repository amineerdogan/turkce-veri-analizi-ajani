import json
import pandas as pd
from dotenv import load_dotenv
from google import genai

DOSYA = "data/raw/nufus_il.xls"
MODEL = "gemini-3.5-flash-lite"

# 1. Soruyu JSON dosyasından al
with open("benchmark/sorular_nufus.json", encoding="utf-8") as f:
    sorular = json.load(f)
soru = sorular[1]["soru"]

# 2. Veri önizlemesi: dosyanın ilk 8 satırı
ham = pd.read_excel(DOSYA, header=None, nrows=8)
onizleme = ham.to_string()

# 3. Modele gönderilecek metni (istemi) hazırla
istem = f"""Aşağıdaki soruyu cevaplayan bir Python (pandas) kodu yaz.

Soru: {soru}

Veri dosyası: {DOSYA}
Dosyanın ilk 8 satırı:
{onizleme}

Kodu tek bir python kod bloğu içinde ver ve sonucu print() ile yazdır."""

print("===== MODELE GİDEN İSTEM =====")
print(istem)

# 4. Modele gönder ve cevabı yazdır
load_dotenv()
istemci = genai.Client()
cevap = istemci.models.generate_content(model=MODEL, contents=istem)

print("===== MODELİN CEVABI =====")
print(cevap.text)