import json
import os
import re
import subprocess
import sys
import time
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import errors

DOSYA = "data/raw/nufus_il.xls"
SORU_DOSYASI = "benchmark/sorular_nufus.json"
MODEL = "gemini-3.5-flash-lite"
SORU_NO = 3   # 0'dan sayılır: 3 = 4. soru (belde/köy nüfusu en yüksek il)
K = 3         # en fazla düzeltme hakkı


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


# YENİ: Traceback'ten hata iletisini ve hatalı satırı çıkarır
def hatali_satiri_bul(kod, hata):
    satirlar = [s for s in hata.strip().splitlines() if s.strip()]
    hata_iletisi = satirlar[-1] if satirlar else hata
    numaralar = re.findall(r'File "<string>", line (\d+)', hata)
    if not numaralar:
        return hata_iletisi, "(bulunamadı)"
    satir_no = int(numaralar[-1])
    kod_satirlari = kod.splitlines()
    if 1 <= satir_no <= len(kod_satirlari):
        return hata_iletisi, f"{satir_no}. satır: {kod_satirlari[satir_no - 1].strip()}"
    return hata_iletisi, "(bulunamadı)"


def ilk_istem(soru, onizleme):
    return f"""Aşağıdaki soruyu cevaplayan bir Python (pandas) kodu yaz.

Soru: {soru}

Veri dosyası: {DOSYA}
Dosyanın ilk 8 satırı:
{onizleme}

Kodu tek bir python kod bloğu içinde ver ve sonucu print() ile yazdır."""


# YENİ: Hata sonrası modele gönderilecek istem
def duzeltme_istemi(soru, onizleme, kod, hata_iletisi, hatali_satir):
    return f"""Aşağıdaki soruyu cevaplamak için yazdığın kod çalışırken hata verdi.

Soru: {soru}

Veri dosyası: {DOSYA}
Dosyanın ilk 8 satırı:
{onizleme}

Yazdığın kod:
```python
{kod}
```

Hata iletisi:
{hata_iletisi}

Hataya yol açan satır:
{hatali_satir}

Kodu düzelt. Düzeltilmiş kodun tamamını tek bir python kod bloğu içinde ver ve sonucu print() ile yazdır."""


# YENİ: Düzeltme döngüsü
def ajan(istemci, soru, onizleme, k):
    kayitlar = []
    istem = ilk_istem(soru, onizleme)
    for deneme in range(k + 1):
        print(f"\n===== {deneme + 1}. DENEME =====")
        cevap_metni = modele_sor(istemci, istem)
        kod = kodu_ayikla(cevap_metni)
        cikti, hata = kodu_calistir(kod)
        kayitlar.append({"deneme": deneme + 1, "kod": kod, "cikti": cikti, "hata": hata})

        if hata is None:
            print("Kod hatasız çalıştı. Çıktı:", cikti.strip())
            return cikti, kayitlar

        hata_iletisi, hatali_satir = hatali_satiri_bul(kod, hata)
        print("Kod hata verdi:", hata_iletisi)
        print("Hatalı satır:", hatali_satir)
        istem = duzeltme_istemi(soru, onizleme, kod, hata_iletisi, hatali_satir)

    print(f"\n{k} düzeltme hakkı bitti; kod hâlâ hata veriyor.")
    return None, kayitlar


if __name__ == "__main__":
    with open(SORU_DOSYASI, encoding="utf-8") as f:
        sorular = json.load(f)
    secilen = sorular[SORU_NO]

    onizleme = pd.read_excel(DOSYA, header=None, nrows=8).to_string()

    load_dotenv()
    istemci = genai.Client()

    print("Soru:", secilen["soru"])
    cikti, kayitlar = ajan(istemci, secilen["soru"], onizleme, K)

    print("\n===== ÖZET =====")
    print("Deneme sayısı:", len(kayitlar))
    print("Son çıktı:", cikti.strip() if cikti else "(yok)")
    print("Altın cevap:", secilen["altin_cevap"])