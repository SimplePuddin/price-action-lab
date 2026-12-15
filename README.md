# PriceAction Research Lab 4.0

Yerel XAUUSD araştırması ve bağımsız sanal cüzdanlar. EURUSD kaydı korunur. Önce KILAVUZ.txt dosyasını oku. Bu depo 4.0 sürümünün düzenlenebilir kaynaklarını, testlerini ve [test sonuçlarını](evidence/DOGRULAMA.md) içerir. Gerçek veya demo hesaba emir göndermez.

## GitHub kopyasını hazırlama

Piyasa verileri, örnek girdiler, gömülü Python ve üretilmiş panel yerel tutulur. Windows'ta orijinal 4.0 kaynak ZIP'ini İndirilenler klasörüne al. Devir ZIP'in varsa içinden yalnız PriceAction_Lab_4_0_Kaynak_Kod.zip dosyasını çıkar. CMD'yi bu depo klasöründe aç.

```bat
set PYTHONUTF8=1
py -3.12 -B prepare_local.py "%USERPROFILE%\Downloads\PriceAction_Lab_4_0_Kaynak_Kod.zip"
py -3.12 -B build.py 4.0 deneme
deneme\BASLA.cmd
```

Hazırlık komutu arşiv özetini doğrular, yalnız eksik girdileri yerel olarak çıkarır ve mevcut farklı dosyaların üzerine yazmaz. Hazır uygulama deneme klasöründedir. Orijinal 4.0 test raporları evidence/4.0 altındadır. Geliştirme sırasında kişisel verileri, arşivleri veya üretilen uygulama klasörlerini Git'e ekleme.

## Geliştirme

web/ ve research/ değişikliklerini görmek için yeni bir klasöre derle. Üretilen BASLA.html, bridge/panel.gz ve dashboard.py özeti birlikte değişir. Windows CMD için örnek komutlar aşağıda. Python 3.12 ve testlerde Node.js 24 ile Chromium kullanıldı.

```bat
set PYTHONUTF8=1
py -3.12 -B build.py 4.0 deneme
deneme\BASLA.cmd
```

Sadece arşivde çalışmak için üçüncü taraf Python paketi gerekmez. Komut satırı ile aynı motor kullanılabilir.

```bat
py -3.12 -B bridge\laboratory.py --source train > dort_yil.json
py -3.12 -B bridge\laboratory.py --source utc --start 2026-01-04 --end 2026-01-14 > ocak.json
py -3.12 -B bridge\laboratory.py --source csv --file XAUUSD_M5.csv --events takvim.csv > yerel.json
```

## Temiz kurulum ve test

Test için tam Python kullan. Gömülü Windows dağıtımı uygulamanın çalıştırıcısıdır. İlk iki komut test araçlarını kurar. LAB_BROWSER mevcut bir Chromium tabanlı tarayıcının tam yoludur. Çıktı klasörünü her sınama için yeni seç.

```bat
py -3.12 -m venv test_env
test_env\Scripts\python.exe -m pip install -r requirements-test.txt
set "LAB_BROWSER=C:\Program Files\Google\Chrome\Application\chrome.exe"
set PYTHONUTF8=1
test_env\Scripts\python.exe -B release.py 40 denetim
```

Linux üzerinde Python 3.12.16, Playwright 1.62.0, NumPy 2.3.5, Chromium 143 ve Node.js 24.24.0 kullanıldı. LAB_BROWSER yolunu değiştir. Örneğin `LAB_BROWSER=/usr/bin/chromium python -B release.py 40 denetim`. Testler gerçek MT5 gerektirmez. release.py arşivi geçici dizinlere açar, özetleri doğrular, Python, JavaScript, tarayıcı ve kayıtlı fiyat akışı testlerini çalıştırır. Başarısız testte teslim ZIP’i üretilmez. checks/verify40.py içindeki sentetik örnekler yalnız kabul denetiminin iki sonucunu sınar. Uygulamanın veri alanına yazılmaz.

## Karar yolu

- bridge/market.py kaynak doğrulaması ve saat dönüşümünü yapar. Saat denetimini tekrarlamak için kendi UTC M5 dışa aktarımını ve H4 içeren kendi SQLite kopyanı bridge/market.py betiğine iki konumsal parametre olarak ver. Veritabanı salt okunur açılır. Paket yalnız toplu ölçümleri içerir.
- bridge/laboratory.py sürümlü kayıt tablosunu, izinleri, karar ve rapor sözleşmesini içerir. strategy, regime, candidates, paper ve telemetry modülleri FAZ3 kurallarını uygular. Geçmiş veride kapanıştan sonra gelen ilk geçerli açılış ve o anda bilinen makas kullanılır. M5 verisinden UTC üst mumları oluşturulur. MT5 okuyucusu ise kapanmış doğal üst mumları tercih eder. Bu iki yöntem farklı sonuç üretebilir.
- selector, memory, exits, context, learning ve league aynı olaylardan ayrı incelemeler üretir. Hafıza her karar için yalnız önceki uygun kapanışlarda ölçeklenir. Gerçek M1 arşivi yoksa M1 uydurulmaz. Takvim CSV'si geçmiş deneye özgüdür. Model araştırma çıktısı olarak kalır.
- desk ve server yalnız yerel bağlantıyı yönetir. recorder, MT5 kimliği ve demo durumunu denetler. forward canlı gözlemleri, gate ana sanal cüzdanı yönetir. Kod veya plan değişikliği yeni kimlik üretir. Önceki onaylar taşınmaz. Yerel kaydı elle düzenleme.
- PLAN.json ve MIMARI.md varsayımları açıklar. Planı değiştirirken ilgili risk sabitlerinin paper.py, candidates.py ve exits.py ile tutarlılığını yeniden test et. Tarihsel raporları canlı doğrulamaya aktaran yol yoktur.
- legacy/FAZ3_Regresyon.zip yalnız orijinal 64 dosyalık test ve sonuç arşividir. KİRAZ geçmişini incelemek için ayrı geçici klasöre aç. İçinde `python -B -m unittest discover -s tests` ve `python -B tests/run_research.py --out yenile` komutlarını kullan. Bu arşivi uygulama dizinine açma. Eski başlatıcıları çalıştırmak gerekmez.
- packaging/python.zip, Python 3.12.10 Windows x64 embeddable dağıtımıdır. Özet build.py içinde sabittir. packaging/signature kaynağa ait imza kaydıdır. MetaTrader5 ve NumPy yalnız demo bağlantısını seçtiğinde yüklenir. Bağlantı sürümleri ve özetleri bridge/connector.py içindedir.
- Son kaynak 4.0'a aittir. Önceki sürümlerin birebir çıktıları ayrı yayımlanan ZIP'lerdir. Önceki sürüm parametresiyle son kaynağı derlemek, eski ikili dosyaların birebir tekrarını garanti etmez.

## Doğrulama sınırı

Windows 11 x64 başlatıcısı, gerçek demo terminali ve Windows bildirim teslimi bu ortamda çalıştırılmadı. Yeni piyasa verisinde başarı doğrulaması bekleniyor. İncelenen tarihler keşif kapsamındadır. Sadece araştırma ve paper trading için kullanılmalıdır.
