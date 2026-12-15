# PriceAction Research Lab __V__ • XAUUSD

## İlk gününü oynat

1. ZIP’i tamamen ayıkla. Bu klasördeki BASLA.html dosyasını güncel Edge veya Chrome ile aç. Geçmiş testi için MT5, Python ve internet gerekmez.
2. 2.2 kullanıyorsan Hata analizi ekranında kapanışları incele. Tarihsel eğitim 2.3 ile başlar. Tüm özellikler için 3.0 kullan.
3. Tarihsel eğitim → 14 Ocak 2026’yı dene. Sistem 13.45 UTC’de yapıyı gördüğünde durur. Grafiğin sağında henüz gelecek yoktur. +1 mum ile sonraki beş dakikayı göster. İşlem açılırsa giriş, stop ve hedefi takip et. Sona git ile günü bitir. Standart varsayımlarla bir kapanış, −14,77 sanal USD görmelisin.
4. Başka bir gün için iki takvimde aynı tarihi seç. Deneyi hazırla, Oynat veya Sonraki yapı düğmesini kullan. Hız her 260 ms’de ilerletilmesi istenen mum sayısıdır. Büyük arşivler kısa süre bekletebilir. Önceki yedi takvim gününe kadar olan fiyatlar süreleri hazırlayabilir. İlk seçili gün öncesinden işlem veya öğrenme sonucu alınmaz.
5. Dört yıllık deney için 2022–2025 kaynağını seç. Arşivin açılmasını bekle. Deneyi hazırla → Sona git. Kapanışları ve karar listesini ayrı indir. Tarih, maliyet ve kural değişiklikleri ancak yeni deney hazırlanırken uygulanır. Her yeni deney sıfırdan başlar. Tarayıcı kapandığında geçici deney silinir. İndirilmiş kayıtlar sende kalır.
6. 3.0’da Deney dosyası → Baştan doğrula ve Deney dosyasını indir. Bu kayıt geçmiş raporudur. Yeni veride kuralı denemek için Sınavı hazırla → Kural kaydını indir. Daha sonra Sabit kuralı yeni bir dönemde dene bölümünde bu JSON ve daha yeni XAUUSD CSV dosyasını seç.
7. Canlı sanal cüzdanı kullanmak için ILK_ADIMLAR.txt dosyasındaki MT5 adımlarını izle. Yalnız geçmiş testi için mevcut 2.1.1 kaydını durdurmana gerek yoktur. Aynı anda ikinci bir MT5 kayıt hizmeti başlatma. Geçişte eski hizmeti kapat, veri_21 klasörünü yedekle ve yeni klasöre ilk çalıştırmadan önce kopyala. Bu sürüm eski cüzdanın hesap kurallarını değiştirmez.

## Özellikler birikimli gelir

| Sürüm | Eklenen araç |
|---|---|
| 2.2 | Hata analizi, kapanış maliyeti, risk aşımı ve veri kesintisi. Canlı modda yalnız sanal cüzdanın kapanışlarını okur. |
| 2.3 | Sıralı piyasa tekrarı, tarihler, hız, teklif maliyetleri ve CSV. |
| 2.4 | Her kararın piyasa türü ile kapanmış günlük yön karşılaştırması. |
| 2.5 | Açılış ve haber çevresinde fiyat değişimi, hareket aralığı ve sağlanmışsa tick sayısı. |
| 2.6 | Kademeli risk hafızası ve sabit riskle aynı dönemi karşılaştırma. |
| 2.7 | İşlem kapandıktan sonra bekle, ters yön, 15 dakika gecikme ve geniş stop. |
| 2.8 | Kural adaylarını aynı aralıkta bağımsız sanal hesaplarla karşılaştırma. |
| 2.9 | Kronolojik seçim, dondurulmuş sınav ve maliyet stres testi. |
| 3.0 | Tek ekranda deney kaydı, doğrulama, kuralı dışa aktarma ve yeni CSV üzerinde sınama. |

## Deneyin sınırı

- XAUUSD araştırmasıdır. EURUSD kaydı ve eski araştırma sekmeleri korunur. Yeni araştırma ekranı canlı hesaba, demo bakiyesine ve sanal işlem motoruna emir veya yeni model göndermez. Ayrı çalıştırılmış başka bir robotu yönetmez.
- Dahili veri 2022–2025 için 283.077 M5 ve 2026 için 35.269 M5 mumdur. Kaynaklar V8/Veri içinde. İlk serinin saati belirsizdir. 10.00–19.00 penceresi bu seride dosya saatine uygulanır. Seans ve haber etkileri hesaplanmaz. İkinci seri UTC’dir ve işlem penceresi hafta içi 10.00 dahil, 19.00 hariç Türkiye saatidir. İki kaynak tek bir kesintisiz seri gibi birleştirilmez. Daha önce incelenmiş veri bağımsız ileri doğrulama sayılmaz.
- Kendi verin için Kayıt sekmesinden XAUUSD M1 ya da M5 mumlarını indir. Tek sembol, tek süre, saniye olarak UTC mum açılışı ve en fazla 500.000 satır kullan. Başlık symbol,frame,t,o,h,l,c,ticks,real,spread. Örnek XAUUSD,M5,1768398000,4600,4602,4599,4601,,, . Sayı ayracı noktadır. Yükleyici satırları sıraya koyar ve eksik aralıkları doldurmaz. M1 verisi olmayan zamanlara yapay bir dakikalık fiyat üretilmez.
- Her adımda önce önceki kapanıştan kalan niyet yalnız yeni açılış fiyatıyla değerlendirilir. Ardından pozisyonun o mumdaki sonucu ve en son kapanmış süreler işlenir. H4 ve H1 yapısı, M15 kapanışı ve M5 teyidi V8 fiyat kurallarına dayanır. M1 ve önceki gün bağımsız doğrulama filtreleridir. D1, önceki gözlenen takvim gününün en az 12 saat veri içeren açılış ve kapanışıdır. Tatil ve eksik saatler nedeniyle kurum D1 mumuyla aynı olmayabilir. İçinde boşluk olan alt süreler birleştirilmez. H1 ve H4 pencereleri piyasa kapanışlarını atlayabilir.
- Bekleyen niyetin açılışı eksikse giriş iptal edilir. Sabit makas, iki yönlü kayma ve gidiş dönüş komisyonu uygulanır. M5 ve M1 içindeki gerçek fiyat sırası bilinmez. Aynı mumda stop ve hedef görülürse stop önce sayılır. Stop ötesi boşluk ilk gözlenen fiyatla, hedef ötesi boşluk en fazla hedefle değerlendirilir. Mum içi çıkışa mumun bitiş saati yazılır. MFE ve MAE yalnız çıkış öncesindeki tamamen bitmiş mumları ölçer. Açık pozisyonlar ve son mumdaki bekleyen kararlar zorla kapatılmaz. Bakiye ve en büyük düşüş kapalı sonuçlara dayanır. İki saatlik süre, tek açık pozisyon, günlük adet kotası olmadan %0,25 planlanan işlem riski, %0,50 günlük kayıp bütçesi, 30 dakika kayıp molası ve 10 kat nominal sınır kullanılır. Fiyat boşluğu bütçeyi aşabilir. Modellenmeyen swap, gerçek emir gecikmesi ve derinlik sonucu değiştirebilir.
- Öğrenme kuralı her yapı ve piyasa türü için son 30 geçerli kapanışı tutar. En az 12 sonuç ve negatif ortalama net R varsa sonraki risk bütçesi yarılanır. Pozitif veya sıfır ortalamada normal bütçeye döner. 1R başlangıçtaki USD riskidir. Kayıt boşluklu kapanışlar performansta kalır ama öğrenmeye girmez. Zarar etiketi bir sonuç sınıfıdır. Stratejinin hatasının nedenini kanıtlamaz. Alternatifler ancak kapandıktan sonra görünür, öğrenmeye katılmaz.
- Kural adayları temel, trend yönü, yüksek oynaklıktan kaçınma, yalnız ters dönüş, günlük yön uyumu, 1,5R ve 2,5R hedefleri ve gerçek M1 varsa dakika teyididir. Adaylar aynı temel sinyalin önceden tanımlanmış varyantlarıdır. Hızlı deneyin ilk %60’ında eğitim, sonraki %20’sinde doğrulama, son %20’sinde sınav vardır. Bölmeler satır sayısına göredir. Her bölümde başlangıç bakiyesi sıfırlanır. Açık işlemler sonraki bölüme taşınmaz. Önceki fiyatlar yalnız hazırlık içindir. Doğrulamada ve sınavda eğitim hafızası sabittir. Eğitimde 12 ve doğrulamada 5 kapanış koşulunu sağlayan adaylar arasında en yüksek doğrulama neti seçilir. Uygun aday yoksa temel kural raporlanır. Bu eşikler güvenilirlik kanıtı değildir. Aynı dönem tekrar açılabilir. Yerel tekrar uyarısı tarayıcıya ve adrese bağlıdır, değiştirilemez kilit sağlamaz.
- Çift maliyet testi girişleri ve lotları baştan hesaplar. Daha az zarar veya daha yüksek net, maliyet artışının faydalı olduğunu göstermez. Sabit kural JSON içindeki SHA-256 verinin kazara değişimini bulur, kimlik imzası değildir. Yeni seri seçili dönem sonundan itibaren aynı mum süresinde olmalıdır. Saat dilimi belirsiz eğitim kaydından sonra bir gün ek boşluk istenir. Dosyanın daha önce görülmediği doğrulanamaz. Farklı veri sağlayıcıları ve seans saatleri sonuçları etkiler.
- Takvim, Tokyo, Londra ve New York için Seanslar sekmesindeki yerel saat varsayımlarını kullanır. Dört Fed kararı arşiv örneğidir. Canlı haber akışı veya piyasa tatil takvimi yoktur. Özel olay listesi için utc,event başlığı, örneğin 2026-01-28T19:00:00Z,FOMC kullan. 60 dakika önce ve sonra eksiksiz veri aranır. Delta fiyat değişimini, aralık hareket genişliğini, tick fiyat güncelleme sayısını gösterir. Boş değer bilinmiyor demektir.

## Resmî karar saatleri

- https://www.federalreserve.gov/newsevents/pressreleases/monetary20260128a.htm
- https://www.federalreserve.gov/newsevents/pressreleases/monetary20260318a.htm
- https://www.federalreserve.gov/newsevents/pressreleases/monetary20260429a.htm
- https://www.federalreserve.gov/newsevents/pressreleases/monetary20260617a.htm

