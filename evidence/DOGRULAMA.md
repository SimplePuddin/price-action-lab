# PriceAction Research Lab • 15 Aralık 2026

## Neyi sınadık?

Her satır farklı bir taşınabilir ZIP'e aittir. Python sütunu unittest sayısıdır. Diğer sütunlar günlüklerdeki PASS satırlarını sayar. Bir satır birden fazla denetim içerebilir. Aynı denetimler sürümler arasında tekrarlandığından tek bir test sayısı olarak toplanmamalıdır.

| Sürüm | Python | JS | Klasik tarayıcı | Araştırma ekranı | Araştırma motoru | Simüle akış ekranı | Durum |
|---|---:|---:|---:|---:|---:|---:|---|
| 3.1 | 88 | 19 | 109 | 8 | 16 | — | Geçti |
| 3.2 | 88 | 19 | 109 | 8 | 19 | — | Geçti |
| 3.3 | 88 | 19 | 109 | 8 | 21 | — | Geçti |
| 3.4 | 88 | 19 | 109 | 8 | 26 | — | Geçti |
| 3.5 | 88 | 19 | 109 | 8 | 29 | — | Geçti |
| 3.6 | 88 | 19 | 109 | 8 | 32 | — | Geçti |
| 3.7 | 88 | 19 | 109 | 8 | 42 | — | Geçti |
| 4.0 | 88 | 19 | 109 | 8 | 53 | 15 | Geçti |

Linux x64, Python 3.12.16, Node.js 24.24.0, Chromium 143.0.7499.0 ve Playwright 1.62.0 kullanıldı. Test sırasında ZIP her grup için ayrı geçici dizine açıldı. Klasik uyumluluk sınaması için LAB_GAP_HARD_MS değeri 15000 yapıldı. Klasik testlerdeki kasıtlı arayüz bozulması mesajları kurtarma denetimine aittir. Her sürüm altında sonuç kimliği, günlükler, arşiv sonuçları ve masaüstü ile dar ekran görüntüleri bulunur. Klasik ekranların ek görselleri 4.0 altında. Klasik sanal cüzdan testleri eski işlevin yalıtılmış örnekleridir. 4.0 Araştırma ekranının eski cüzdandan yeni giriş başlatamadığı ayrıca sınandı.

## Gerçekleştirilen deney

2022–2025 arşivinde 283.077 M5 mumu ve 37.127 kontrol vardı. 328 kontrolde üst mum eksikti, 5 kontrolde bir sonraki açılış bulunamadı, 36.480 kontrolde yapı yoktu ve 314 kontrolde bir V8 yapısı bulundu. Yeni ileri doğrulama sayacı bu sonuçlarla artmaz. Aşağıdaki tutarlar tüm dönem için net sanal USD değerleridir. Maliyet değişince her hesap baştan açıldı. Makas, kayma ve komisyon değişince giriş sayısı da değişir.

| Kural | Kapanış 1× | 1× | 1,5× | 2× |
|---|---:|---:|---:|---:|
| V8 Tam | 219 | 253,22 | −16,43 | −89,17 |
| V8 K12 | 149 | −18,86 | −81,245 | −36,58 |
| Elma Trend | 56 | 423,99 | 236,565 | 192,26 |
| Seçici | 76 | 465,91 | 127,59 | 25,55 |
| Limon, yalnız araştırma | 39 | −41,71 | −88,92 | −23,88 |

İlk hazırlık dönemi dışarıda bırakıldığında V8 Tam net 239,94 USD. Yarıştaki 4 hesapta 226 farklı giriş anı ve 44 ortak giriş var. Adaylar aynı piyasayı gördü. En yüksek geçmiş sonucu seçip gelecekte de süreceğini varsaymıyoruz. KİRAZ, eski FAZ3 tablosunda her iki kesit ve iki şok filtresi durumunda negatif. Ayrıntı denetim/KIRAZ.csv içinde. candidates.csv ilk pencereyi dışarıda bırakır. full.csv bütün dönemi kapsar. RANGE piyasa tanımı korunur.

Lojistik model için eğitim, doğrulama ve sınavda sırasıyla 94, 65 ve 60 uygun işlem bulundu. Sınavda Brier hatası lojistik modelde 0,265747, kuralda 0,248803 ve sabit taban oranda 0,250000 çıktı. Daha düşük değer daha iyidir. Model etkinleştirilmedi. Kurallar kullanılır. İleri doğrulamada aday başına 160 geçerli kapanış, 26 hafta ve 180 gün alt sınırları, üç maliyet, haftalık belirsizlik alt sınırları, kârlı aylar ve risk denetimleri birlikte aranır. Bu eşiklerin yeterli olacağı garanti edilmez. Ana sanal cüzdan henüz bekliyor. Onay çıksa bile gerçek veya demo emir yetkisi vermez.

## Kaynak, saat ve veri sınırları

GIRDILER.sha256 iki başlangıç dosyasını doğrular. PLAN.json ve ilk özet sekiz teslimatta aynıdır. 3.0.1 temel paketinde 88, yalıtılmış orijinal FAZ3 paketinde 222 eski test çalıştı. FAZ3 çıktısındaki full.csv yeniden üretilip orijinaliyle bayt düzeyinde karşılaştırıldı. 4.0 kaynak ZIP'i temiz klasöre açıldı, uygulama yeniden derlenip tüm 4.0 kontrolleri çalıştırıldı. Üretilen ZIP'in SHA-256 özeti aynı. Python ve JavaScript sayıları farklı biçimde metne dönüştürdüğü için ilk ham JSON özetleri farklıdır. İkisine de aynı JSON yazımı uygulandığında 4.443.055 baytlık çıktı birebir eşleşti. denetim/normalized.log bu denetimin sonucudur.

XAUUSD MT5 arşivinde 7 Temmuz 2025 ile 14 Aralık 2026 arasında 99.999 M5 kaydı vardı. 2025 ortak dönemindeki 34.548 mumun tüm açılış, yüksek, düşük ve kapanış fiyatları Avrupa yaz saati +3, kış saati +2 varsayımıyla eşleşti. Kalan tarihler için bu bir çıkarımdır. Açılış çalışması güvenilir kesitle sınırlıdır. Altı yerel H4 açılışında UTC 4 saatlik sınıra göre iki saat fark vardı. Dört tam H4, kendi sınırlarından oluşturulduğunda eşleşti. Bu dar örnek yıl geneline genellenemez. Boş M5 aralıkları piyasa kapanışlarını da içerir. Geçmiş arşivde gerçek makas gözlenmediğinden 0,20 USD/ons varsayıldı. Geçmiş deneydeki haber ve tatil kapsamı içe aktarılan takvimle sınırlıdır. Veri dosyaları örtüştüğünde ek doğrulama sayılmaz.

## Kapsam ve tekrar

4.0 tarayıcı kapalıyken 14 Ocak 2026 hareketini yeniden oynatan kontrollü yerel akışta bir gölge işlemi −14,77 USD ile kapandı. Sunucu, arayüz ve SQLite gerçek uygulama bileşenleridir. Fiyatlar test girdisidir. Aynı kapanış 4–14 Ocak arşiv deneyinde de doğrulandı. Ana sanal hesap açılış yapmadı. Sahte terminal denemesinde hesap türü okuma sırasında değişti, bağlantı kesildi ve fiyatlar kaydedilmedi. Bildirim tekrarı ile geri çekme işlevini sınayan sentetik kayıtlar yalnız geçici test ortamındadır.

Windows x64 çalıştırıcısının dosya başlığı, Python sürümü, modül yolu ve paket özetleri denetlendi. Gerçek Windows açılışı, terminale bağlanma, ilk kurulumda veri okuyucu bağımlılıklarının yüklenmesi ve bildirim teslimi yerinde sınanmadı. Uyku ve kopma kontrollü zaman damgalarıyla sınandı. Uygulama bilgisayar kapalıyken tarama yapmaz.

TESLIM.sha256, sekiz ZIP ve kaynak ZIP'inin özetlerini içerir. Windows PowerShell üzerinde `Get-FileHash .\PriceAction_Lab_4_0.zip -Algorithm SHA256` çıktısını ilgili satırla karşılaştırabilirsin. Kaynakta README.md ile testlerin yeniden çalıştırılma adımları bulunur. denetim/extra.py ek sınaması temiz kaynak klasöründen çağrılır. parity.py ölçümünün göreli yolları derleme alanına aittir. Kişisel terminal dışa aktarımları ve kullanıcı veritabanları arşivlere alınmadı.
