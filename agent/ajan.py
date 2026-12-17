import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import errors

DOSYA = "data/raw/nufus_il.xls"
SORU_DOSYASI = "benchmark/sorular_nufus.json"
KAYIT_DOSYASI = "logs/denemeler.jsonl"
MODEL = "gemini-3.5-flash-lite"
K = 3                  # en fazla düzeltme hakkı
SORULAR_ARASI_BEKLEME = 5  # saniye; dakikalık kotaya takılmamak için


def kodu_ayikla(metin):
    baslangic = metin.find("```python")
    if baslangic == -1:
        return metin.strip()
    baslangic = baslangic + len("```python")
    bitis = metin.find("```", baslangic)
    if bitis == -1:
        bitis = len(metin)
    return metin[baslangic:bitis].strip()


# DEĞİŞTİ: Artık metinle birlikte token sayılarını da döndürüyor; 429 hatasında da bekliyor
def modele_sor(istemci, istem, en_fazla_deneme=4):
    for deneme in range(1, en_fazla_deneme + 1):
        try:
            cevap = istemci.models.generate_content(model=MODEL, contents=istem)
            kullanim = cevap.usage_metadata
            token = {
                "girdi": kullanim.prompt_token_count if kullanim else None,
                "cikti": kullanim.candidates_token_count if kullanim else None,
                "toplam": kullanim.total_token_count if kullanim else None,
            }
            return cevap.text or "", token
        except errors.ServerError:
            print(f"  Sunucu yoğun ({deneme}. deneme). 30 saniye bekleniyor...")
            time.sleep(30)
        except errors.ClientError as hata:
            if hata.code == 429:
                print(f"  Kota sınırı ({deneme}. deneme). 60 saniye bekleniyor...")
                time.sleep(60)
            else:
                raise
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


# DEĞİŞTİ: Her denemenin token sayısını da kaydediyor
def ajan(istemci, soru, onizleme, k):
    kayitlar = []
    istem = ilk_istem(soru, onizleme)
    for deneme in range(k + 1):
        print(f"  {deneme + 1}. deneme...", end=" ")
        cevap_metni, token = modele_sor(istemci, istem)
        kod = kodu_ayikla(cevap_metni)
        cikti, hata = kodu_calistir(kod)
        kayitlar.append({"deneme": deneme + 1, "kod": kod, "cikti": cikti,
                         "hata": hata, "token": token})

        if hata is None:
            print("hatasız çalıştı.")
            return cikti, kayitlar

        hata_iletisi, hatali_satir = hatali_satiri_bul(kod, hata)
        print("hata:", hata_iletisi)
        istem = duzeltme_istemi(soru, onizleme, kod, hata_iletisi, hatali_satir)

    print(f"  {k} düzeltme hakkı bitti; kod hâlâ hata veriyor.")
    return None, kayitlar


# YENİ: Denemeleri kayıt dosyasına ekler (her deneme bir satır)
def kaydet(kayitlar, soru_kaydi, calisma_id, k):
    os.makedirs(os.path.dirname(KAYIT_DOSYASI), exist_ok=True)
    with open(KAYIT_DOSYASI, "a", encoding="utf-8") as f:
        for kayit in kayitlar:
            satir = {
                "calisma_id": calisma_id,
                "zaman": datetime.now().isoformat(timespec="seconds"),
                "soru_id": soru_kaydi["id"],
                "model": MODEL,
                "k": k,
                **kayit,
            }
            f.write(json.dumps(satir, ensure_ascii=False) + "\n")


# YENİ: Bütün soruları sırayla çalıştırır ve özet tablo yazar
def tum_sorulari_calistir(istemci, k):
    with open(SORU_DOSYASI, encoding="utf-8") as f:
        sorular = json.load(f)
    onizleme = pd.read_excel(DOSYA, header=None, nrows=8).to_string()
    calisma_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    print(f"Çalışma: {calisma_id} | model: {MODEL} | k = {k} | {len(sorular)} soru\n")

    ozet = []
    for soru_kaydi in sorular:
        print(f"[{soru_kaydi['id']}] {soru_kaydi['soru']}")
        cikti, kayitlar = ajan(istemci, soru_kaydi["soru"], onizleme, k)
        kaydet(kayitlar, soru_kaydi, calisma_id, k)
        ozet.append({
            "soru_id": soru_kaydi["id"],
            "deneme_sayisi": len(kayitlar),
            "durum": "çalıştı" if cikti is not None else "hata",
            "son_cikti": (cikti or "").strip().replace("\n", " ")[:60],
            "altin_cevap": soru_kaydi["altin_cevap"],
        })
        time.sleep(SORULAR_ARASI_BEKLEME)

    print("\n===== ÖZET =====")
    print(pd.DataFrame(ozet).to_string(index=False))
    print(f"\nTüm denemeler kaydedildi: {KAYIT_DOSYASI}")


if __name__ == "__main__":
    load_dotenv()
    istemci = genai.Client()
    tum_sorulari_calistir(istemci, K)