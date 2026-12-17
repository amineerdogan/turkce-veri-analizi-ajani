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

## Gözlem 2: nufus_002 (ortalama nüfus), gemini-3.5-flash-lite, 8 Aralık 2026
- Modelin cevabı: nan
- Altın cevap: 1.062.866,27
- Ne oldu: Model header=None kullandı ve iloc[5:] ile Toplam satırını doğru
  şekilde dışarıda bıraktı; dipnotları da dropna ile temizledi. Ancak 2025
  nüfusunu 2. sütun yerine boş olan 3. sütundan aldı. Sütundaki bütün değerler
  NaN olduğu için dropna sonrası hiç satır kalmadı ve ortalama nan çıktı.
  [0, 2] yazılsaydı cevap tam olarak doğru olacaktı.
- Hata türü (görünür mü, sessiz mi?): sessiz (kod hata vermeden çalıştı),
  ancak sonuç nan olduğu için insan gözüyle kolay fark ediliyor
- Düzeltme döngüsü yakalar mıydı? Neden? Yakalamazdı, çünkü kod hata
  mesajı üretmedi.
- İlgili tuzak: T09 (boş ayraç sütunları)
- Gözlem 1 ile karşılaştırma: Aynı soru, istem ve modelle farklı bir kod
  üretildi ve farklı bir hata yapıldı. Her soru deneylerde birkaç kez
  tekrarlanmalı.
- Açık soru: Kod hata vermese bile sonuç nan ya da boş çıkarsa ajan bunu
  hata saymalı mı? Saymalıysa hangi yapılandırmanın parçası olmalı?
## Gözlem 3: nufus_002 (ortalama nüfus), gemini-3.5-flash-lite, 8 Aralık 2026
- Modelin cevabı: 1062866.2716 (doğru)
- Altın cevap: 1.062.866,27
- Ne oldu: Kod ilk kez program tarafından otomatik çalıştırıldı. Model Gözlem 1'deki
  gibi skiprows=4 kullandı ve header=None yazmadı; Toplam satırı yine sütun adı oldu.
  Ancak bu sefer iloc[1:] yerine "Toplam" içeren satırları filtreledi; hiçbir il
  atılmadı ve cevap doğru çıktı.
- Not: Cevap doğru ama gerekçe yanlış. Model hâlâ ilk satırın Toplam olduğunu sanıyor
  ve yazdığı filtre hiçbir satırı etkilemiyor.
- Gözlem 1–3 özeti: Aynı soru, istem ve modelle 3 denemede 1 doğru, 2 sessiz hata.

## Gözlem 4: nufus_004 (belde/köy nüfusu en yüksek il), gemini-3.5-flash-lite, k=3, 8 Aralık 2026
- Sonuç: 2 denemede doğru (Afyonkarahisar)
- 1. deneme: ValueError: attempt to get argmax of an empty sequence (24. satır, idxmax).
  Filtrelemeden sonra tablo boş kalmış. Kodun tamamı kaydedilmediği için nedeni kesin değil.
- 2. deneme: Hata iletisi ve hatalı satır geri verildi; model kodu düzeltti, cevap doğru.
- Önem: Düzeltme döngüsünün gerçek modelle ilk başarılı örneği (H1).
- Gözlem 2 ile karşılaştırma: Boş tablo sorunu mean() ile sessiz (nan), idxmax() ile
  görünür (ValueError) oluyor. Hatanın sessiz mi görünür mü olacağını kullanılan işlem de belirliyor.
- Eksik: Denemelerin kodu dosyaya kaydedilmiyor → kayıt adımı gerekli.
- Açık soru: Model cevabı cümle içinde yazıyor; puanlama için ya istem ya da karşılaştırma yöntemi belirlenmeli.

## Deney 1: 7 nüfus sorusu, gemini-3.5-flash-lite, k=3, 17 Aralık 2026 (calisma_id: 20261217-100841)
- Sonuç: 5/7 doğru, 2/7 sessiz hata. 8 model çağrısı, 9.708 token.
- nufus_002 (yanlış): skiprows=4 ile Toplam satırı başlık oldu. Model başlığı temizlemek için
  str.contains("Toplam-Total|İl", case=False) filtresi yazdı; "il" içeren Bilecik ve Kilis de silindi.
  Yeni hata türü: başlık temizleme filtresinin veriyi de yakalaması (Türkçe İ/i eşleşmesi).
- nufus_007 (yanlış): skiprows=5 ile Adana satırı başlık oldu, 24 yerine 23. 1. denemede SyntaxError
  vardı; düzeltmede yalnızca yazım hataları giderildi, skiprows hatası kaldı.
  → Döngü görünür hatayı düzeltti, aynı koddaki sessiz hatayı kaçırdı.
- nufus_006 (doğru): Model artış hızını "binde" olarak doğru yazdı (T07'ye düşmedi).
- nufus_004: Önceki iki çalıştırmada ilk denemede hata veren soru bu sefer ilk denemede doğru.
- Genel: İki sessiz hata da çok satırlı başlıkların temizlenmesi sırasında oluştu.