# IoT Sensör Ağlarında Veri İletimi, Hata Tespiti ve Wireshark ile Paket Analizi

**Data Communications Dersi Proje Raporu**

| Öğrenci No | Ad Soyad |
|------------|----------|
| 2310213025 | Ahmet Selçuk Kayci |
| 2310213055 | Seyhan Ali Etdöğer |
| 2310213067 | Muhammet Emin Karaman |

Grup Adı: ESS Quest   Tarih: Aralık 2026

**Atanan senaryo** — Hata enjeksiyonu: Character Deletion, Multiple Bit Flips, Burst Error. Hata tespiti: Parity Bit, 2D Parity, Hamming Code.

@@pagebreak

## 1. Proje Amacı ve Atanan Senaryo
Bu projede IoT ortamındaki sensör verisinin bir ağ üzerinden iletilmesi, iletim sırasında oluşabilecek veri bozulmalarının tespit edilmesi ve ağ trafiğinin analiz edilmesi amaçlanmıştır. Sistem, Python soket programlama (TCP) ile geliştirilen üç bağımsız programdan oluşur: Client 1 (IoT sensör düğümü), Server (ağ geçidi ve hata enjektörü) ve Client 2 (izleme merkezi). IoT sensör ağlarında sıcaklık, nem ve hava kalitesi gibi ölçümler bir ağ geçidi üzerinden merkezî bir izleme sistemine iletilir; bu yolda oluşabilecek bozulmalar verinin güvenilirliğini doğrudan etkiler.

Gruba atanan senaryo:
- Hata enjeksiyonu (Server): Character Deletion, Multiple Bit Flips, Burst Error (ayrıca doğrulama amacıyla No Error seçeneği)
- Hata tespiti (Client 1 ve Client 2): Parity Bit, 2D Parity, Hamming Code

Ağ trafiği Wireshark ile yakalanmış; iki TCP bağlantısı, üçlü el sıkışma, paket yapısı ve bozulmanın ağdaki yansıması incelenmiştir.

## 2. Sistem Mimarisi
Üç bağımsız Python programı (yalnızca standart kütüphane, `socket`) aynı bilgisayarda 127.0.0.1 üzerinde çalışır ve iki ayrı TCP bağlantısıyla haberleşir:

```
client1.py  --TCP :5000-->  server.py  --TCP :5001-->  client2.py
(IoT sensör)               (gateway + hata enjektörü)   (izleme merkezi)
```

| Program | Görev |
|---------|-------|
| client1.py | Sensör verisini (DATA) üretir veya kullanıcıdan alır; yalnızca DATA üzerinden Parity, 2D Parity ve Hamming kontrol değerlerini hesaplar ve paketi Server'a gönderir |
| server.py | Paketi ayrıştırır; SENSOR_ID ve kontrol bilgisine dokunmadan yalnızca DATA alanını seçilen senaryoya göre bozar; işlemi terminale yazar, server_log.txt dosyasına kaydeder ve paketi Client 2'ye iletir |
| client2.py | Gelen DATA üzerinden üç algoritmayı yeniden hesaplar, Client 1'in kontrol değerleriyle karşılaştırır ve yöntem başına sonucu tablo olarak gösterir |

Paket formatı (birleşik):

```
SENSOR_ID|DATA|PARITY:<b>;2DPARITY:<satirlar>_<sutunlar>;HAMMING:<hex>\n
SENSOR01|TEMP=28.5;HUM=65;AIR=42|PARITY:1;2DPARITY:11001110010001001011111_00101111;HAMMING:83A2EA8E7FC4AE07F909EBA
```

## 3. Uygulama (Implementation)
**Bağlantı yapısı.** client2.py 5001 numaralı portta dinler; server.py önce Client 2'ye bağlanır, ardından 5000 numaralı portta Client 1'i bekler; client1.py Server'a bağlanır. Başlatma sırası: client2, server, client1.

**Client 1.** Sensör verisi rastgele üretilir veya elle girilir. `r` seçeneği son DATA'yı aynı veriyle yeniden gönderir; böylece her hata enjeksiyonu aynı sensör verisi üzerinde test edilir. Gönderici hesaplama adımları (parity, 2D parity matrisi, Hamming kod kelimeleri) ekrana yazılır.

**Server.** Her paket için menüden senaryo seçilir (1: No Error, 2: Character Deletion, 3: Multiple Bit Flips, 4: Burst Error). Bozma yalnızca DATA alanına uygulanır; senaryo, bozulan bit konumları ve yeni DATA terminale ve server_log.txt dosyasına yazılır.

**Client 2.** Alıcı, yeniden hesapladığı değerleri ve Hamming sendromlarını bayt bazında gösterir; ardından yöntem başına sonuç tablosunu basar. Sonuçlar client2_log.txt dosyasına yazılır.

**Çerçeveleme.** TCP bir bayt akışı olduğundan mesaj sınırları paket sonundaki `\n` karakteriyle belirlenir; alıcı tamponu `\n` karakterinde böler. Bit çevirme DATA içinde `\n` (0x0A) üretecekse Server o bozmayı yeniden seçer. SENSOR_ID ilk `|` karakterine, kontrol alanı son `|` karakterine göre ayrıldığından bozuk DATA içinde `|` oluşsa bile ayrıştırma bozulmaz. Aktarım Latin-1 kodlamasıyla yapılır; böylece 0x80–0xFF aralığına kayan bozuk baytlar bire bir taşınır.

**Önemli kod parçaları.** Gönderici ve alıcıda aynı mantıkla çalışan algoritmalar (client1.py):

@@code client1.py parity_bit
@@code client1.py two_d_parity
@@code client1.py hamming_check

Hata enjeksiyon fonksiyonları (server.py):

@@code server.py character_deletion
@@code server.py multiple_bit_flips
@@code server.py burst_error

Alıcıdaki Hamming tespit ve düzeltme mantığı (client2.py):

@@code client2.py check_hamming

## 4. Hata Enjeksiyonu ve Hata Tespit Yöntemleri
### 4.1 Hata Tespit Algoritmaları
Tüm algoritmalar DATA'nın bayt dizisi üzerinde çalışır. Gönderici (Client 1) ve alıcı (Client 2) hesaplama adımları programlarda ekrana yazdırılır.

Örnek hesap — DATA = `TEMP=28.5;HUM=65;AIR=42` (23 bayt = 184 bit):
- Parity: 83 adet '1' bulunur; 83 mod 2 = 1 olduğundan even parity biti 1'dir.
- 2D Parity: satır pariteleri `11001110010001001011111`, sütun pariteleri `00101111`; kontrol değeri `2DPARITY:11001110010001001011111_00101111`.
- Hamming: bayt başına 1 hex hane; `HAMMING:83A2EA8E7FC4AE07F909EBA` (ör. 'T' = 01010100 için kontrol değeri 8).
- Alıcı aynı hesabı alınan DATA üzerinde tekrarlar ve gönderilen değerlerle karşılaştırır.

#### 4.1.1 Parity Bit (even parity)
DATA'nın ikilik gösterimindeki toplam '1' sayısı çift olacak şekilde tek bir bit üretilir: parity = (1'lerin sayısı) mod 2. Alıcı aynı hesabı yapar ve gönderilen bitle karşılaştırır. Yöntem yalnızca tek sayıda bit değişimini yakalayabilir.

#### 4.1.2 2D Parity
Her bayt matrisin bir satırıdır (8 sütun). Her satır için bir satır paritesi, her sütun (bit konumu) için bir sütun paritesi hesaplanır. Gönderilen değer `satir_pariteleri_sutun_pariteleri` biçimindedir (n satır biti + 8 sütun biti). Tek bit hatası, hatalı satır ve sütunun kesişiminden konumlandırılabilir. Karakter silindiğinde satır sayısı değişir; bu uzunluk/çerçeve uyuşmazlığı (frame mismatch) geçerli bir hata tespiti olarak raporlanır.

#### 4.1.3 Hamming Code (12,8)
Her bayt için 4 kontrol biti (p1, p2, p4, p8) hesaplanır. Kod kelimesinde konumlar 1–12'dir; kontrol bitleri 1, 2, 4 ve 8 konumlarında, 8 veri biti ise 3, 5, 6, 7, 9, 10, 11 ve 12 konumlarındadır. Her kontrol biti, konum numarasında kendi biti 1 olan konumları kapsar. Alıcı kontrol bitlerini yeniden hesaplayıp gönderilenle XOR'lar; sonuç (sendrom) hatalı bitin konumunu verir:
- sendrom = 0: hata yok,
- sendrom veri konumlarından biri: tek bit hatası; ilgili bit çevrilerek düzeltilir,
- aksi halde (1, 2, 4, 8 veya 13–15): çoklu bit hatası, düzeltilemez.

Kontrol değerleri bayt başına bir hex hane olarak gönderilir (DATA ile aynı uzunlukta); karakter silindiğinde bu uzunluk uyuşmaz ve hata tespit edilir. Tespit ve düzeltme sonuçları ayrı raporlanır. Yanlış düzeltmeyi (miscorrection) yakalamak için Client 2, düzeltilmiş veriyi Parity ve 2D Parity değerleriyle çapraz doğrular; uyuşmazsa sonuç `CORRECTION UNRELIABLE` olarak işaretlenir.

### 4.2 Hata Enjeksiyon Yöntemleri
Tüm yöntemler yalnızca DATA alanına uygulanır; SENSOR_ID ve kontrol bilgisi değiştirilmez.

| Yöntem | Uygulama |
|--------|----------|
| Character Deletion | Rastgele bir indeksteki karakter silinir; uzunluk bir azalır |
| Multiple Bit Flips | Verinin ikilik gösteriminde farklı konumlardan 2–4 bit (veya kullanıcının girdiği sayıda) ters çevrilir |
| Burst Error | Ardışık, kesintisiz bir bit bloğu (3–16 bit veya kullanıcı seçimi) ters çevrilir |
| No Error | Doğrulama amacıyla veri değiştirilmeden iletilir |

Server her bozmayı terminale ve server_log.txt dosyasına yazar: senaryo, değiştirilen bit konumları, bayt bazında önce/sonra ikilik değer ve yeni DATA.

## 5. Wireshark Analizi
Yakalama, "Adapter for loopback traffic capture" arayüzünde yapılmış ve yalnızca `tcp.port == 5000 || tcp.port == 5001` paketleri capture.pcapng dosyasına kaydedilmiştir (27 paket). Sistemde iki ayrı TCP bağlantısı vardır:

| Bağlantı | Kaynak → Hedef | SYN seq (raw) | SYN-ACK seq / ack (raw) | Veri paketleri |
|----------|----------------|---------------|-------------------------|----------------|
| 1: Client 1 ↔ Server | 127.0.0.1:57853 → 127.0.0.1:5000 | 2002784093 | 2973225966 / 2002784094 | 4 × 116 bayt |
| 2: Server ↔ Client 2 | 127.0.0.1:57851 → 127.0.0.1:5001 | 2204824977 | 1727667160 / 2204824978 | 3 × 116 + 1 × 115 bayt |

İkinci bağlantıyı Server başlattığı için Wireshark'ta bu bağlantının "client" tarafı Server'dır.

### 5.1 TCP Bağlantısı ve Üçlü El Sıkışma
Her iki bağlantıda SYN, SYN-ACK ve ACK adımları gözlenmiştir. Şekil 1'de bağlantı 1'in el sıkışması, veri ACK'leri ve FIN ile kapanışı; Şekil 2'de `tcp.flags.syn == 1` filtresiyle iki bağlantının SYN ve SYN-ACK paketleri görülmektedir. Göreli numaralarla SYN paketi `Seq=0`, SYN-ACK paketi `Seq=0, Ack=1`, son ACK `Seq=1, Ack=1` taşır; SYN bayrağı bir sıra numarası tükettiği için ilk veri baytı `Seq=1` ile gönderilir. Bağlantı 1'in kapanışı `[FIN, ACK]` → `[ACK]` → `[FIN, ACK]` → `[ACK]` sırasıyla gerçekleşmiştir.

![Şekil 1: Client 1 ↔ Server (port 5000) bağlantısı: üçlü el sıkışma, ACK paketleri ve FIN ile kapanış (filtre: tcp.port == 5000 && tcp.len == 0)](ekran_goruntuleri/SS-1a_handshake_client1-server_port5000.png)

![Şekil 2: İki bağlantının SYN ve SYN-ACK paketleri (filtre: tcp.flags.syn == 1 && (tcp.port == 5000 || tcp.port == 5001))](ekran_goruntuleri/SS-1b_handshake_iki_baglanti_SYN.png)

### 5.2 Veri Paketleri ve TCP Alanları
Veri paketleri `[PSH, ACK]` bayraklıdır ve her biri 116 bayt payload taşır (Şekil 3). Şekil 4'te Client 1 → Server yönündeki ilk veri paketinin (Paket 7), Şekil 5'te Server → Client 2 yönündeki ilk veri paketinin (Paket 9) TCP alanları açılmıştır: Source/Destination Port, Sequence Number (göreli 1), Acknowledgment Number (göreli 1), Header Length (20 bayt), Flags (0x018: PSH, ACK), Window, Checksum ve TCP payload (116 bayt). Payload içinde SENSOR01, DATA ve kontrol bilgisi (PARITY, 2DPARITY, HAMMING) açık metin olarak okunabilmektedir.

![Şekil 3: Veri paketleri (tcp.len > 0): her paket 116 bayt; Character Deletion paketinde Server → Client 2 yönünde Len = 115](ekran_goruntuleri/SS-2a_veri_paketleri_listesi_Len.png)

![Şekil 4: Paket 7 (Client 1 → Server, 57853 → 5000) TCP başlık alanları ve payload](ekran_goruntuleri/SS-2b_TCP_alanlari_client1-server_paket1555.png)

![Şekil 5: Paket 9 (Server → Client 2, 57851 → 5001) TCP başlık alanları ve payload](ekran_goruntuleri/SS-2c_TCP_alanlari_server-client2_paket1557.png)

### 5.3 ACK Mekanizması
Alıcı, art arda aldığı son bayttan sonraki bayt numarasını Acknowledgment Number olarak döndürür: ACK = Seq + payload uzunluğu. Yakalamadan örnekler:

| Paket | Yön | Seq | Len | Karşılık gelen ACK |
|-------|-----|-----|-----|--------------------|
| 7 → 8 | Client 1 → Server | 1 | 116 | Ack = 117 |
| 11 → 12 | Client 1 → Server | 117 | 116 | Ack = 233 |
| 9 → 10 | Server → Client 2 | 1 | 116 | Ack = 117 |
| 13 → 14 | Server → Client 2 | 117 | 115 | Ack = 232 (117 + 115) |

Gönderici bir ACK almazsa segmenti yeniden gönderir; güvenilir iletim bu mekanizmayla sağlanır. Server paketi yeni bir TCP bağlantısıyla ilettiği için iki bağlantının seq/ack numaraları birbirinden bağımsızdır.

### 5.4 Bozulmanın Payload'da Olduğunun Kanıtı
Şekil 6'da Client 1 → Server akışı (`tcp.stream eq 89`) görülmektedir: dört paketin tamamında DATA aynıdır ve toplam akış 464 bayttır. Şekil 7'de Server → Client 2 akışı (`tcp.stream eq 88`) görülmektedir; toplam 463 bayttır ve DATA şu şekilde bozulmuştur:
1. Temiz paket.
2. `AIR=4`: Character Deletion, sondaki `2` silinmiştir.
3. `HUL=65;.IR=42`: Multiple Bit Flips, `M` karakteri `L`'ye, `A` karakteri 0x01 kontrol karakterine dönüşmüştür.
4. `HUMB.5;AIR=42`: Burst Error, 8 ardışık bit çevrilmiştir.

Her satırda SENSOR01 ve `PARITY:...;2DPARITY:...;HAMMING:...` alanı değişmemiştir; TCP başlık alanları (portlar, bayraklar, header length) normaldir. Dolayısıyla bozulma TCP başlığında değil, yalnızca uygulama katmanı verisinde (TCP payload) gerçekleşmiştir. Character Deletion paketinde Server → Client 2 yönündeki Len değeri 115'e düşmüştür (Paket 13); Client 1 → Server yönünde aynı paket 116 bayttır (Paket 11).

TCP'nin kendi checksum'ı bu bozulmayı yakalayamaz: Server veriyi uygulama katmanında değiştirip yeni bir TCP segmenti oluşturduğundan segmentin checksum'ı bozuk veriye göre yeniden hesaplanır. Bu nedenle hata tespiti uygulama katmanında yapılmak zorundadır.

![Şekil 6: Client 1 → Server akışı (tcp.stream eq 89): DATA tüm paketlerde aynı, toplam 464 bayt](ekran_goruntuleri/SS-3a_stream89_client1-server_temiz.png)

![Şekil 7: Server → Client 2 akışı (tcp.stream eq 88): DATA bozulmuş, toplam 463 bayt](ekran_goruntuleri/SS-3b_stream88_server-client2_bozuk.png)

### 5.5 Wireshark ve Uygulama Sonuçlarının Korelasyonu
| Paket (Server → Client 2) | Wireshark'ta görülen | Client 2 sonucu (Şekil 8 ve 9) |
|---------------------------|----------------------|--------------------------------|
| 9 | Temiz DATA, Len = 116 | Üç yöntem de DATA OK |
| 13 | `AIR=4`, Len = 115 | Üçü de ERROR DETECTED (uzunluk uyuşmazlığı); düzeltme mümkün değil |
| 17 | `HUL=65;.IR=42`, Len = 116 | Parity kaçırdı; 2D Parity ve Hamming tespit etti; Hamming düzeltti |
| 21 | `HUMB.5;AIR=42`, Len = 116 | Parity kaçırdı; 2D Parity ve Hamming tespit etti; düzeltme güvenilmez |

Yakalamanın sonunda (Paket 27) Client 2 programı sonlandırıldığı için bağlantı 2 `RST` ile kapanmıştır; bu durum uygulamanın sonlandırılma biçiminden kaynaklanır ve veri aktarımını etkilemez.

## 6. Test Sonuçları
Dört senaryo aynı sensör verisi (`TEMP=28.5;HUM=65;AIR=42`) üzerinde, Client 1'deki `r` (tekrar gönder) seçeneğiyle test edilmiştir. Tablo, Wireshark kaydıyla aynı çalıştırmanın Client 2 çıktısıdır (Şekil 8 ve 9; client2_log.txt). Enjeksiyon konumları rastgele seçildiğinden başka bir çalıştırmada bozulan konumlar farklı olabilir.

| Senaryo | Parity | 2D Parity | Hamming tespit | Hamming düzeltme |
|---------|--------|-----------|----------------|------------------|
| No Error | DATA OK | DATA OK | DATA OK | Gerekmedi |
| Character Deletion (`2` silindi, 23 → 22 bayt) | ERROR DETECTED | ERROR DETECTED (23 satır gönderildi, 22 alındı) | ERROR DETECTED (23 kontrol hanesi, 22 bayt) | Mümkün değil (uzunluk uyuşmazlığı) |
| Multiple Bit Flips (bit 103 ve 137; byte 12 ve 17) | DATA OK (kaçırdı) | ERROR DETECTED (byte 12 ve 17) | ERROR DETECTED (byte 12 ve 17) | CORRECTED (Parity ve 2D Parity ile doğrulandı) |
| Burst Error (bit 105–112, 8 bit; byte 13 ve 14) | DATA OK (kaçırdı) | ERROR DETECTED (8 sütunun hepsi hatalı) | ERROR DETECTED (byte 14) | CORRECTION UNRELIABLE: düzeltilmiş veri `HUMB65`, orijinal `HUM=65` |

![Şekil 8: Client 2 sonuçları: No Error ve Character Deletion](ekran_goruntuleri/SS-4a_client2_paket1-2.png)

![Şekil 9: Client 2 sonuçları: Multiple Bit Flips ve Burst Error](ekran_goruntuleri/SS-4b_client2_paket3-4.png)

Burst Error satırı dikkat çekicidir: 8 bitlik blok iki bayta yayıldığı için Hamming, byte 14'te tek bitlik bir hata görmüş ve yanlış bit düzeltmiştir (`HUMB65`). Client 2, düzeltilmiş veriyi Parity ve 2D Parity ile çapraz kontrol ederek bunu UNRELIABLE olarak işaretlemiştir. Parity ise çift sayıda (8) bit değiştiği için hatayı kaçırmıştır. Ayrıca byte 13'teki 7 bitlik bozulma Hamming sendromu tarafından görülmemiştir: bozulan veri bitlerinin konumları (5, 6, 7, 9, 10, 11, 12) XOR'landığında sonuç 0 çıkar; hata yalnızca 2D Parity'nin satır paritesinde (byte 13) görünür.

### 6.1 Kaçırılan Hatalar (False Negative) ve Teknik Gerekçeleri
Aşağıdaki durumlar DATA = `TEMP=28.5;HUM=65;AIR=42` üzerinde kodla doğrulanmıştır.

| Algoritma | Kaçırdığı hata | Teknik gerekçe |
|-----------|----------------|----------------|
| Parity Bit | Çift sayıda bit çevirme; çift uzunluklu burst; '1' sayısı çift olan bir karakterin silinmesi (ör. M = 0x4D, dört adet '1') | Tek bit, tüm verideki '1' sayısının tek/çift olmasını kodlar; çift sayıda değişim bu eşlik değerini değiştirmez |
| 2D Parity | Bir dikdörtgenin dört köşesindeki bitlerin değişmesi (iki baytta aynı iki sütun) | Her satır ve sütunda çift sayıda değişim oluşur; tüm satır ve sütun pariteleri korunur. Aynı hata Parity Bit tarafından da kaçırılır; Hamming yakalar |
| Hamming (12,8) | Aynı baytın üst üç bitinin (veri konumları 3, 5, 6) çevrilmesi; bayt içinde konumları XOR'landığında 0 veren bit kümeleri | 3 ⊕ 5 ⊕ 6 = 0 olduğundan sendrom 0 çıkar. Ayrıca aynı baytta iki bit hatası, sendromun yanlış bir veri konumunu göstermesine ve yanlış düzeltmeye yol açabilir |

### 6.2 Karakter Silme
Karakter silindiğinde bit/bayt uzunluğu değiştiği için matris (2D Parity) ve blok (Hamming) tabanlı algoritmalar çerçeve uyuşmazlığı bildirir; bu, geçerli bir tespittir. Düzeltme yapılamaz, çünkü silinen karakterin konumu ve değeri bilinemez.

### 6.3 Karşılaştırma
| Özellik | Parity | 2D Parity | Hamming (12,8) |
|---------|--------|-----------|----------------|
| Ek yük | 1 bit | n + 8 bit | 4 bit / bayt (%50) |
| Tek bit hatası | Tespit | Tespit ve konumlama | Tespit ve düzeltme |
| Çift bit / burst | Genelde kaçırır | Çoğunlukla yakalar | Çoğunlukla yakalar; düzeltme garantisi yok |
| Karakter silme | Pariteye bağlı | Uzunluktan yakalar | Uzunluktan yakalar |

## 7. Sonuç ve Değerlendirme
Üç yöntem de hatasız iletimde doğru sonuç vermiş (DATA OK), bozulmalarda ise farklı kapasitelerde tespit sağlamıştır. Parity Bit en az ek yükle çalışır; ancak çift sayıdaki bit değişimlerini ve çift uzunluklu burst hatalarını kaçırır. 2D Parity, bozulmaları çok daha geniş bir aralıkta yakalar ve tek bit hatasını konumlayabilir; yine de dikdörtgen örüntülü çift hataları kaçırabilir. Hamming Code ek yükü en yüksek yöntemdir; tek bit hatalarını düzeltebilir, ancak çoklu bit hatası ve karakter silmede düzeltme garantisi yoktur ve bazı örüntüler (ör. üst üç bit) sendromu 0 yaparak gözden kaçabilir. Hamming düzeltmesinin tek başına güvenilir olmadığı, bu nedenle düzeltilmiş verinin ek bir kontrolle doğrulanması gerektiği gözlenmiştir.

Wireshark incelemesi, bozulmanın TCP başlığında değil uygulama katmanı verisinde (TCP payload) gerçekleştiğini göstermiştir. TCP'nin güvenilir iletimi (sıra numarası, ACK) ve checksum'ı, uygulama katmanında yapılan bu tür bozulmaları fark etmez; bu nedenle uygulama katmanında ayrıca hata tespiti yapılması gerekir.

## Ekler
- Ek-A: client1.py, server.py, client2.py
- Ek-B: capture.pcapng (Wireshark kaydı)
- Ek-C: server_log.txt, client2_log.txt, sonuc_tablolari.txt
- Kaynak kod deposu: https://github.com/parzival6564-ai/datacom
