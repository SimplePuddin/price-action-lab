# PriceAction Research Lab __V__

## 2.1 • Yerel sanal cüzdan

**Sınır.** MT5 demo kimliği ve bağlantısı doğrulanır. XAUUSD, EURUSD fiyatları ve geçmiş mumlar okunur. Cüzdan hesap bakiyesi veya sermaye bilgisini kullanmaz. Sanal motorun girdileri XAUUSD mumları, zaman farkı ve alış/satış fiyatlarıdır. EURUSD yalnız kayıt ve saat kontrolü içindir. MT5 emir adaptörü yoktur. Harici V8 robotu bu pakette yoktur. Ayrı çalışan bir robotun emirleri Lab tarafından engellenemez. İsteğe bağlı eski günlük izleme, cüzdan aktifken veya açık işlem varken devre dışıdır.

**Karar sırası.** UTC olarak kaydedilen son 1.600 kapalı M5 mumundan sunucu saat farkıyla M15, H1, H4 hesaplanır. Eksik parçalar birleştirilmez. Son 6 tamamlanmış H4 ve H1, 10 ardışık M15 ile son M5 kontrol edilir. Mevcut H4 ve H1 pencereleri işlem aralarını atlayabilir. Önceki haftaların saat farkı bilinmiyorsa yeni haftada yeterli mum toplanana kadar işlem çıkmayabilir. V8’in üç fiyat yapısı ve Türkiye saatiyle hafta içi 10.00–19.00 filtresi uygulanır. Her yeni M15 kapanışından itibaren 45 saniye içinde ilk uygun gözlem değerlendirilir. Etkinleştirme anından önceki kararlar ve aynı kararın tekrarı engellenir. Daha eski veya gelecekteki fiyatla yeni işlem açılmaz. Haber takvimi, gecikmeli emir kuyruğu, kısmi dolum, gerçek kurum lot kuralları ve orijinal V8’in bütün risk motoru modellenmez.

**USD hesap defteri.** 1 lot 100 ons, en küçük miktar 1 ons. LONG girişte ask, çıkışta bid kullanır. SHORT girişte bid, çıkışta ask kullanır. Her iki fiyat, işlem yönünün aleyhine varsayılan 0,05 USD/ons kaydırılır. Net = yön × (çıkış − giriş) × ons − gidiş dönüş komisyonu. Varsayılan komisyon lot başına toplam 7 USD. Makas ve kayma gerçekleşme fiyatlarının içindedir. Bunları maliyet sütununda görmek netten ikinci kez düşüldükleri anlamına gelmez. Makas maliyeti giriş ve çıkış makaslarının yarılarının toplamı × ons. Kayma tutarı iki yön × ons × kayma. Yerel bakiye kapanışta güncellenir. Açık sonuç, güncel fiyatla tahmini net çıkıştır. Swap, vergi ve faiz yoktur.

**Koruma.** Tek sanal pozisyon açık kalabilir. Günlük giriş adedi sınırı yoktur. Risk bütçesi, bakiyenin %0,25’i ile gün başı bakiyesinin %99,5’i üzerinde kalan tutarın küçüğüdür. Öğrenme çarpanı işlem başına bütçeyi azaltabilir. Gün başı tutarı o gün ilk aday incelenirken alınır. Planlanan risk, stop mesafesi, iki yöndeki kayma ve komisyonu kapsar. Nominal büyüklük en fazla bakiyenin 10 katıdır. Tam onsa aşağı yuvarlanır. Yetersiz bütçe, yüksek makas ve uygun olmayan stop mesafesi girişi engeller. Fiyat boşluğu planlanan riski aşabilir. Kayıp sonrası 30 dakika beklenir. Hedef kayma öncesindeki giriş ile stop mesafesinin yaklaşık iki katıdır. Azami süre iki saat veya Türkiye saatiyle 21.00. Çıkış koşulu ilk gözlenen uygun fiyatla uygulanır.

**Akış.** Saat onayı sonrası en fazla 12 saniye yaşındaki yeni fiyat işlenir. İki sorgu arasındaki kayıtlı fiyatlar sırasıyla kontrol edilir. Aynı milisaniyedeki belirsizlikte aleyhte fiyat önce denenir. Eksik fiyat geçmişi kaçan tetiklere yol açabilir. Açık işlemde 15 saniyeden uzun güncelleme boşluğu veya yeniden başlatma varsa yeni girişler durur. Bulunabilen fiyatlarla izleme sürer. Kesintili veya elle kapanan sonuçlar bakiye ve düşüş hesabında kalır, öğrenmeden çıkar. Duraklatma pozisyonu kapatmaz. Aynı cüzdan ve kapanış kaydı tek SQLite işleminde yazılır.

**Öğrenme.** Her yapının en son 30 geçerli net R değeri izlenir. 1R, girişte hesaplanan USD riskidir. En az 12 geçerli gözlem oluştuğunda ortalama negatifse sonraki işlem için risk çarpanı 0,5 olur. Ortalama sıfır veya üzerine dönünce çarpan 1 olur. Bu sayılar araştırma varsayımlarıdır. Sinyal kuralları kendiliğinden değişmez. Öğrenme yöntemi kârlılığı kanıtlamaz. Kâr faktörü pozitif net sonuçlar toplamının negatif net sonuçların mutlak toplamına oranıdır. Kayıp yoksa oran gösterilmez. En büyük düşüş sadece kapanış bakiyesi üzerinden ölçülür.

**Arşiv.** BASLA.html açılışı, 35.269 UTC M5 mumu üzerinde önceden hesaplanmış 2.1 deneyini gösterir. Varsayılan sabit makas 0,20 USD/ons. Standart ve iki kat maliyet ayrı koşulardır. M5 açılışı bid varsayılır. Mum içinde önce ters aşırı uç, sonra olumlu uç kontrol edilir. Açılış boşluğunda ilk fiyat, mum içinde ilgili seviye kullanılır. Mum içi çıkış zamanları gerçek tick saati değildir. CSV’de artı 100 ve 200 saniye sıralama amaçlı sentetik zamanlardır. Standart koşulda 23 kapanışta −46,06 USD, iki kat maliyette 23 kapanışta −37,04 USD ölçüldü. Maliyetler lotu ve girişleri değiştirdiğinden iki deney aynı sabit işlem listesini kullanmaz. Tarihsel sonuçlar canlı cüzdana eklenmez. Eski V8 örneği de ayrı tutulur. Demo ve gerçek işlem aşamaları bu sürümde yoktur.

**CSV.** source veri kaynağını, t kararın UTC saniyesini, ms ve end giriş ve çıkışın UTC milisaniyesini gösterir. d yön (+1 LONG, −1 SHORT), k yapı (1 kırılım, 2 trend yönünde süpürme, 3 karşı yön), oz ons, sl stop, tp hedef, risk planlanan USD kayıp, gap veri kesintisi, learn girişte uygulanan çarpan, eligible öğrenmeye katılım, r net R ve balance kapanış sonrası USD bakiyedir.

## 2.0 • Altın PA V8

- V8 arşivine ait ARCHIVE8, kullanıcı dosyasına ait PA8 ve doğrudan demo okuması ayrı gösterilir. Özgün arşiv, yalnız yerleşik örnek olarak açılır. Elle yüklenen dosyanın hesap kimliği doğrulanamaz. Günlük başlığı ve olay sırası denetlenir. Günlük imzalı değildir. Kaynağına güvendiğin ve eşleştireceğin hesaptan gelen dosyaları seç.
- İzleme isteği tarayıcıdan dört saniyede bir yenilenir. Yerel hizmet, aynı USD demo hesabının sunucu adı, hesap numarası ve XAUUSD bilgisinden özgün V8 dosya adını hesaplar. Yalnız o terminalin MQL5/Files klasöründeki bu CSV okunur. Sınır 8 MB. İzleme kapanınca veya istek yenilenmeyince hizmetin önbelleği temizlenir. Son okuma tarayıcı belleğinde kalabilir. Siteyi yenilemek seçimi temizler. Günlük Lab veritabanına eklenmez.
- INTENT, OPEN ve kapanış aynı sunucu mum anahtarı ile eşlenir. bar tek başına UTC olarak yorumlanmaz. Karar anı için INTENT utc alanındaki son M15 sınırına kadar kapanmış XAUUSD M5 mumları kullanılır. Eşleşen kapanış yoksa görüntü açılmaz. Eski haftaların saat farkı doğrulanamadıysa aynı kaynağın UTC M5 dosyasını çevrimdışı Kayıt ekranından yükle.
- Net R = günlüğün net USD sonucu / (karar anındaki lot × lot başına USD risk). Manuel çıkışlar toplama dahildir. Kapanmamış işlemler bekler. V8 her işlem için bir güven yüzdesi kaydetmez. Gölge deney, ATR stopuyla yapılan ayrı bir senaryodur. Gerçek dolum, haber süzgeci, emir motoru ve maliyetler yeniden üretilmez.
- V8 fiyat deneyi, M5 üzerinden kapanan M15, H1, H4 mumlarını oluşturur. Yerleşik arşiv ve dosya için UTC, doğrudan demo kaydı için ölçülen saat farkı kullanılır. H4 başlangıcı farklı olan sunucular farklı sonuçlar üretebilir. Fiyat yapıları emir veya kâr olasılığı anlamına gelmez. XAUUSD dışındaki sembollerde bu tarama yapılmaz.

## 1.6.1 • MT5 saat denetimi

Kaynak saati ile bilgisayar UTC saati arasındaki fark saniye olarak ölçülür. İki sembolde 12 saniye geri ile 3 saniye ileri toleransı içinde ortak bir tam saat farkı aranır. Saatleri zaten uyumlu bir akışa düzeltme uygulanmaz. Sıfır dışındaki farklar için iki sembolde ilerleyen üç gözlem, M1 başlangıcı ve tick geçmişiyle eşleşme aranır. Belirsizlikte yazma bekler. Bilgisayarın UTC saatinin doğru olması gerekir. Saat farkı bir tahmindir. Bağımsız bir zaman sunucusuna istek gönderilmez.

Zaman aralığı sorgularına ölçülen fark eklenir, dönen zamanlardan aynı fark düşülür. UTC kaydı bu şekilde oluşturulur. Pazar 20.00 UTC başlayan yaklaşık işlem haftasında ölçülen fark clock_log tablosunda tutulur. Aynı hafta içinde fark değişirse yazım engellenir. Sıfır dışındaki fark eski haftalara otomatik uygulanmaz. İndirilen eski satırlar ham MT5 zamanıyla held_bars ve held_quotes tablolarına ayrılır. Önceki haftaya ait eksiksiz bir UTC serisi bu yolla garanti edilmez. Veri kalitesi alanından ham veriyi indirebilirsin. Oturum raporunda zamanlar ve ölçüm durumu bulunur. Eski 1.6 kayıtları otomatik taşınmaz.

## Veri sözleşmesi • PARL 1

Bu paket araştırma verisini toplar. Research Lab terminale emir göndermez. V8 ile bağlantısı tek yönlüdür. Üstteki sembol ve zaman seçimi yalnız incelemeyi değiştirir. Tarihsel arşiv ile MT5 verileri otomatik karışmaz.

| Kayıt | Alanlar ve birimler |
|---|---|
| bars | symbol,frame,t,o,h,l,c,ticks,real,spread |
| quotes | symbol,ms,bid,ask,last,vol,flags,ordinal |
| events | id,t,kind,msg |
| checks | id,t,symbol,frame,start,end,received,written,rejected,first,last |
| settings | k,v • Kaynak demo sunucu adı |

- SQLite WAL kullanılır. Her kayıt grubunda parametreli ve atomik yazma yapılır. Şifre, kullanıcı adı, hesap numarası ve bakiye veri tabanına yazılmaz. Sunucu adı demo kaynaklarını ayırır.
- t mum açılışının Unix UTC saniyesi, ms fiyat güncellemesinin Unix UTC milisaniyesidir. Zaman aralıklarının alt ucu dahil, üst ucu hariçtir. Açılış, yüksek, düşük, kapanış ile makas ilgili kotasyonun fiyat birimindedir. Makas MT5 bar spread × point olarak çevrilir. Tick kaydında ask−bid ayrıca hesaplanabilir.
- ticks fiyat güncelleme adedidir. real ve vol sağlayıcının verdiği değerlerdir. Sıfır, gerçek piyasa hacminin mevcut olduğu anlamına gelmez. CSV boş alan ölçümün bulunmadığını gösterir. Sayısal değerlerde ondalık noktası kullanılır. CSV tek sembol ve tek süre içerir.
- Mum anahtarı sembol, süre ve açılış zamanıdır. İlk geçerli kayıt korunur. Sonradan düzeltilmiş barlar üzerine yazılmaz. Tick anahtarı tüm kotasyon değerleriyle aynı milisaniyedeki eş kopyanın sırasını içerir. Aynı milisaniyedeki farklı fiyatların kesin sıra bilgisi garanti edilmez.
- Uygulama yalnız terminalin demo hesap türünü kabul eder. Oturum içinde kimlik değişirse yazma durur. Sembol seçimi MT5’in Piyasa Gözlemi listesine ekleme yapabilir. Yerel hizmet sadece 127.0.0.1 üzerinde rastgele port ve oturum adresi kullanır. Bilgisayardaki yerel erişim izinlerini koru.
- Normal koşullarda yaklaşık iki saniyede bir tick aralığı istenir. İlk istekte 60 saniye, bağlantı kopuşundan dönüşte en fazla 300 saniye otomatik kapsanır. Yavaş terminal işlemleri bu süreyi uzatabilir. Yaklaşık 20 saniyede bir araç başına M1, M5, M15, H1, H4, D1 aralıklarında en son 320 tamamlanmış mum istenir. Aktif mum ve saat kontrolüne göre kapanmamış barlar alınmaz.
- Arşivden CSV yüklemek geçici bir tarayıcı işlemidir. 64 MB altı ve en çok 500.000 satır desteklenir. UTC zamanına göre sıralanır, eş kopyalar ayıklanır, çelişkili ve kapanmamış satırlar reddedilir. Web görünümlerinde sorgu başına en fazla 50.000 MT5 mumu açılır. Tam aktarımlar diskten okunur.
- 7.0.1 projesinin UTC arşivinden ayrılan örnekler Mart ve Nisan 2026 tarihli, Ork.ad kaynaklı M5 kayıtlarıdır. Gömülü veride hacim ve makas yoktur. Dosya ve lisans bilgisi ornek/kaynak.json içindedir. Özgün dosya özetleri tam giriş arşivine aittir.

### Arayüz referansları

- https://www.mql5.com/en/docs/python_metatrader5/mt5accountinfo_py
- https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesfrompos_py
- https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py
- https://pypi.org/project/metatrader5/5.0.6231/

@@
## 1.1 • Geçmiş

Başlangıçta önceki mum aktarım izi yoksa 7 gün talep edilir. Daha geniş aralıklar açıkça seçilir. Tick geçmişi 15 dakikalık parçalara ayrılır. İstekler sırayla yürütülür. Uygulama kapanınca yarım kalan kuyruk kendiliğinden devam etmez. Aynı aralığı yeniden isteyebilirsin.

checks içindeki received uygun bulunan satırlar, written yeni satırlar, rejected bozuk satırlardır. İstek hata kayıtları events tablosundadır. Gösterilen atlamalar iki komşu açılışın farkına dayanır. İlk ve son tarih, terminalin geçmiş sınırı, piyasa kapanışları ve sunucu takvimi ayrıca kontrol edilmelidir. Kısmi gün verisi geçerli bir tam gün sayılmaz.

- https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesrange_py

@@
## 1.2 • Denetim

Ayrı bir iş parçacığı her üç saniyede disk alanı, fiyat saati, kayıt döngüsü ve hataları izler. 256 MiB altında yeni döngüler bekler. Başlamış bir yazma işlemi tamamlanabilir. Eşikler uykuda 20 saniye, okuyucu yanıtında 40 saniye, başarılı okumada 75 saniye, fiyat gecikmesinde 120 saniyedir. Aynı uyarı 10 dakika içinde yeniden gönderilmez. Windows oturum mesajı giriş ekranında veya kısıtlı masaüstünde görünmeyebilir. Sistem kendi sürecinin tamamen kapandığını bildiremez. Bildirimler ekrandaki ve diskteki olay kaydına yardımcıdır.

@@
## 1.3 • Seans ve olay istatistiği

Yerel hafta içi nakit piyasa saatleri FX verisi için referans penceresidir. IANA Asia/Tokyo, Europe/London, America/New_York kuralları tarayıcıdan alınır. Tatil ve erken kapanış verisi dahil değildir. Hafta başı ve sonu sınıfları sırasıyla Londra pazartesi 08–10 ve New York cuma 15–16 saatleridir. Ay ve çeyrek sonları son üç UTC takvim günüdür.

Mum değişimi 100 × (kapanış / açılış − 1) ve aralık 100 × (yüksek − düşük) / açılış olarak hesaplanır. Açılıştan önceki ve sonraki birer saatte kesintisiz tüm mumlar gereklidir. Eşleşen açılış öncesi ve sonrası ayrı ayrı özetlenir. H1 ile yarım saatteki olaylar eşleşmeyebilir. Bir saatlik tick sayısı pencere toplamıdır. Ortalama hesapları yalnız mevcut değerleri kullanır. Olay CSV başlığı utc,event şeklindedir. UTC alanında 2026-03-10T13:30:00Z biçimini, adlarda virgül içermeyen metni kullan.

- https://www.jpx.co.jp/english/equities/trading/domestic/01.html
- https://www.londonstockexchange.com/en/resources/faqs/personal-investing
- https://www.nyse.com/markets/hours-calendars

@@
## 1.4 • Tekrar

Her adımda yalnız seçili zamana kadar kapanmış mumlar araştırma ekranına verilir. Hız, geçen kayıtlı mum süresini çarpar. Seans araları atlanır. Sekme arka plana alındığında oynatma duraklar. Tam arşiv tarayıcı belleğinde bulunduğu için dışarıdaki başka bir programın veriye erişmesini engelleyen izolasyon sağlanmaz. V8 için ileride kullanılabilecek ara çıktı Görünen CSV dosyasıdır.

@@
## 1.5 • Sanal gerçekleşme

Karar mumunun kapanışında başlayan deney, karar dahil son 14 gerçek aralığın basit ortalamasını kullanır. Önceki kapanış için bir ek mum gerekir. Stop mesafesi ATR çarpı stop katsayısıdır. Hedef bu mesafenin hedef katsayısıyla çarpımıdır. Giriş bir sonraki mumun açılışından alınır. Geç girişte 15 dakikalık tam mum sayısı beklenir. Ufuk ortak tutulur. Stopu genişleten alternatifte mesafe 1,5 ile çarpılır, hedef fiyat korunur. Uzak hedef denemesinde hedef katsayısı 1,5 ile çarpılır.

Hem hedefe hem stopa temas eden mumda önce stop sayılır. Fiyat stopun ötesinde açılırsa açılıştan, hedefin ötesinde açılırsa hedeften çıkılır. Diğer durumda son mum kapanışı kullanılır. Zaman boşluğu bulunan veya henüz tamamlanmamış dönemler dışarıda kalır. Toplam sabit sürtünme sadece bir kez düşülür. Net R = (yön × (çıkış − giriş) − maliyet) / stop mesafesi. Altın için 0,30 ve euro için 0,00010 yalnız örnek fiyat maliyetleridir. Hacim, piyasa etkisi, finansman ve gerçek dolum modellenmez.

Geriye dönük karşılaştırma ile önceden kilitlenen alıştırmalar farklıdır. Alıştırma kararları tarayıcı belleğinde tutulur. Aralıklar örtüşemez. BEKLE satırı 0 kabul edilir ve kapanmış işlem CSV’sine yazılmaz. Bir veri kaynağını yeniden açmak ayrı bir alıştırma başlatır.

@@
## 1.6 • Güven analizi

Harici işlem CSV başlığı open_utc,exit_utc,score,gross_r,cost_r olmalıdır. Zamanlar Unix UTC saniyesi, puan 0–100, brüt getiri ve pozitif toplam maliyet başlangıç riskinin katlarıdır. Kapalı, çakışmayan, tek stratejiye ve puan tanımına ait bir seri kullan. Kâr ve maliyeti iki kez düşme. Yüklenen seri ayrı değerlendirilir. En çok 100.000 işlem, 12 MB altı dosya kabul edilir.

Net R = gross_r − cost_r. Kazanç, net R değerinin pozitif olmasıdır. Kâr faktörü pozitif net toplamın mutlak negatif net toplama oranıdır. Hiç kayıp yoksa tanımsızdır. Azami düşüş, birikimli net R eğrisinde sıfır dahil önceki zirve ile sonraki dip arasındaki en büyük farktır. Açık pozisyon dalgalanmasını ölçmez. Wilson %95 aralığı z=1,959964 ile bir oran için yaklaşık belirsizliği verir. 30 altındaki örnek sayısı uyarı eşiğidir, diğer gruplar da yetersiz olabilir.

Yalnız olasılık kutusu işaretlenirse Brier = ortalama((puan/100 − kazanç göstergesi)²). Örnek momentum kuralı, teknik puana göre gruplamanın nasıl işlediğini gösterir. Puan dört mumun net yönü ile aynı yöndeki son sekiz kapanış değişiminin sayısına göre 50 + 6 × adet olarak üretilir. Sıfır yönlü adaylar atlanır. İşlem erken kapansa da ufkun sonuna kadar ikinci giriş açılmaz. Bu bir kârlılık veya dış örneklem testi değildir.
