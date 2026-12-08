import json
import os
import subprocess
import sys
import time
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import errors

DOSYA = "data/raw/nufus_il.xls"
MODEL = "gemini-3.5-flash-lite"


def kodu_ayikla(metin):
    baslangic = metin.find("```python")
    if baslangic == -1:
        return metin.strip()
    baslangic = baslangic + len("```python")
    bitis = metin.find("```", baslangic)
    if bitis == -1:
        bitis = len(metin)
    return metin[baslangic:bitis].strip()


def modele_sor(istemci, istem, en_fazla_deneme=4):
    for deneme in range(1, en_fazla_deneme + 1):
        try:
            cevap = istemci.models.generate_content(model=MODEL, contents=istem)
            return cevap.text
        except errors.ServerError:
            print(f"Sunucu yoğun ({deneme}. deneme). 30 saniye bekleniyor...")
            time.sleep(30)
    raise RuntimeError("Model yanıt vermedi. Daha sonra tekrar deneyin.")


# YENİ: Kodu ayrı bir süreçte, süre sınırıyla çalıştıran fonksiyon
def kodu_calistir(kod, sure_siniri=30):
    ortam = dict(os.environ, PYTHONUTF8="1")
    ortam.pop("GEMINI_API_KEY", None)
    try:
        sonuc = subprocess.run(
            [sys.executable, "-c", kod],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=sure_siniri,
            env=ortam,
        )
    except subprocess.TimeoutExpired:
        return "", f"Süre aşımı: kod {sure_siniri} saniyede bitmedi."
    if sonuc.returncode == 0:
        return sonuc.stdout, None
    return sonuc.stdout, sonuc.stderr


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
cevap_metni = modele_sor(istemci, istem)

print("===== MODELİN CEVABI =====")
print(cevap_metni)

# 5. Cevabın içinden kodu ayıkla
kod = kodu_ayikla(cevap_metni)
print("===== AYIKLANAN KOD =====")
print(kod)

# 6. YENİ: Ayıklanan kodu çalıştır ve sonucu altın cevapla yan yana göster
cikti, hata = kodu_calistir(kod)
print("===== ÇALIŞTIRMA SONUCU =====")
if hata is None:
    print("Kod hatasız çalıştı. Çıktı:")
    print(cikti)
else:
    print("Kod hata verdi:")
    print(hata)
print("Altın cevap:", sorular[1]["altin_cevap"])