# Veri notlari: nufus_il.xls

Kaynak: TUIK, illere gore il/ilce merkezi, belde/koy nufusu ve yillik nufus artis hizi (2024-2025)

## Yapi
- Satir 0-1: baslik (TR/EN). Satir 2-3: cok satirli sutun basliklari. Satir 4: Toplam-Total.
- Satir 5-85: 81 il. Satir 86-91: dipnotlar.
- Bos ayrac sutunlari: 3, 6, 9.

## Tuzaklar
- T01 dosya bicimi: .xls, xlrd gerekir
- T02 coklu satir baslik, satir sonlari iceren sutun adlari
- T03 Toplam-Total satiri il degil (cift sayim riski)
- T04 dipnot satirlari veriye karisiyor
- T05 "-" degeri sayi sutununu metne ceviriyor (Adana belde/koy)
- T06 "-" anlami belirsiz: TR "Bilgi yoktur", EN "magnitude null"
- T07 artis hizi binde (promil), yuzde degil
- T08 iki dilli sutun adlari, (1) dipnot isareti
- T09 bos ayrac sutunlari

- T06 GUNCELLEME: '-' degeri 30 buyuksehirde belde/koy yok demek (fiilen 0). Dogrulama: belde/koy toplami 5536693 = dosyadaki Toplam satiri. Dipnot 'Bilgi yoktur' yaniltici.

## Gözlem 1: nufus_002 (ortalama nüfus), gemini-3.5-flash-lite, 6 Aralık 2026
- Modelin cevabı:1.047.606,99
- Altın cevap:1.062.866,27
- Ne oldu: skiprows=4 kullanıldı ama header=None yazılmadı; pandas Toplam-Total
  satırını sütun adı yaptı. Model bunu fark etmeden iloc[1:] ile ilk satırı attı,
  ama atılan satır Adana'ydı. Ortalama 81 yerine 80 il üzerinden hesaplandı.
- Hata türü (görünür mü, sessiz mi?): sessiz
- Düzeltme döngüsü yakalar mıydı? Neden? Yakalamazdı, çünkü kod hatasız çalıştı.
- Yeni hata türü: başlık satırının yanlış yorumlanması sonucu satır kayması