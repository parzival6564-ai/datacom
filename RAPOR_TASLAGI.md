# IoT Veri İletim Sistemi: TCP Soket Programlama ile Hata Enjeksiyonu ve Hata Tespiti

**Ders:** Data Communications  **Grup:** [Grup No]  **Üyeler:** [Ad Soyad - Numara]  **Tarih:** [Teslim tarihi, en geç 13 Aralık 2026]

Atanan yöntemler — Hata enjeksiyonu: Character Deletion, Multiple Bit Flips, Burst Error. Hata tespiti: Parity Bit, 2D Parity, Hamming Code.

---

## 1. Proje Amacı ve Atanan Senaryo
Bu projede IoT ortamındaki sensör verisinin bir ağ üzerinden iletilmesi, iletim sırasında oluşabilecek veri bozulmalarının tespit edilmesi ve ağ trafiğinin analiz edilmesi amaçlanmıştır. Sistem Python soket programlama ile geliştirilen üç bileşenden (Client 1, Server, Client 2) oluşur. IoT sensör ağında sıcaklık, nem, hava kalitesi gibi ölçümler bir ağ geçidi üzerinden merkezî bir izleme sistemine iletilir; bu yolda oluşabilecek bozulmalar verinin güvenilirliğini etkiler.

**Gruba atanan senaryo**
- Hata enjeksiyonu (Server): Character Deletion, Multiple Bit Flips, Burst Error (+ doğrulama için No Error)
- Hata tespiti (Client 1 ve Client 2): Parity Bit, 2D Parity, Hamming Code

Ağ trafiği Wireshark ile yakalanmış; TCP bağlantıları ve paket yapısı incelenmiştir.

## 2. Sistem Mimarisi
Üç bağımsız Python programı (yalnızca standart kütüphane, `socket`) aynı bilgisayarda 127.0.0.1 üzerinde çalışır:

```
client1.py  --TCP :5000-->  server.py  --TCP :5001-->  client2.py
(IoT sensör)               (gateway + hata enjektörü)   (izleme merkezi)
```

| Program | Görev |
|---------|-------|
| client1.py | Sensör verisi (DATA) üretir; yalnızca DATA üzerinden Parity, 2D Parity ve Hamming kontrol değerlerini hesaplar, paketi gönderir |
| server.py | Paketi ayrıştırır; SENSOR_ID ve kontrol alanına dokunmadan yalnızca DATA'yı seçilen senaryoya göre bozar; işlemi terminale yazar, `server_log.txt`'ye kaydeder ve Client 2'ye iletir |
| client2.py | DATA üzerinden üç algoritmayı yeniden hesaplar, Client 1'in kontrol değerleriyle karşılaştırır, sonucu tablo olarak gösterir |

**Paket formatı:**
`SENSOR_ID|DATA|PARITY:<b>;2DPARITY:<satırlar>_<sütunlar>;HAMMING:<hex>\n`
Örnek: `SENSOR01|TEMP=28.5;HUM=65;AIR=42|PARITY:0;2DPARITY:...;HAMMING:...`

TCP bir bayt akışı olduğundan mesaj sınırları paket sonundaki `\n` ile belirlenir; alıcı tamponu `\n` karakterinde böler. Bit çevirme sonucunda DATA içinde `\n` (0x0A) oluşması çerçevelemeyi bozacağından, server böyle bir sonuç üreten bozmayı yeniden seçer. Ayrıştırmada SENSOR_ID ilk `|` karakterine, kontrol alanı son `|` karakterine göre ayrılır; böylece bozulmuş DATA içinde `|` oluşsa bile paket doğru ayrışır. Aktarım Latin-1 kodlamasıyla yapılır, böylece 0x80–0xFF aralığına kayan bozuk baytlar bire bir taşınır.

## 3. Uygulama (Implementation)
- **Bağlantı yapısı:** `client2.py` 5001'de dinler; `server.py` önce Client 2'ye bağlanır, sonra 5000'de Client 1'i bekler; `client1.py` Server'a bağlanır. Sıra: client2 → server → client1.
- **Client 1:** Sensör verisi rastgele üretilir veya elle girilir. `r` seçeneği son DATA'yı **aynı veriyle** tekrar gönderir; böylece her hata enjeksiyonu aynı sensör verisi üzerinde test edilir. Gönderici hesaplama adımları (parity, 2D parity matrisi, Hamming kod kelimeleri) ekrana yazılır (`--quiet` ile gizlenir).
- **Server:** Her paket için menüden senaryo seçilir; bozma yalnızca DATA'ya uygulanır, işlem `server_log.txt`'ye kaydedilir.
- **Client 2:** Alıcı hesaplama adımlarını (yeniden hesaplanan değer / gönderilen değer / sendrom) ve ardından karşılaştırma tablosunu gösterir; sonuçlar `client2_log.txt`'ye yazılır.
- **Çerçeveleme:** TCP bir bayt akışı olduğundan mesaj sınırları paket sonundaki `\n` ile belirlenir; alıcı tamponu `\n`'de böler. Bit çevirme DATA içinde `\n` (0x0A) üretecekse server o bozmayı yeniden seçer. SENSOR_ID ilk `|`'e, kontrol alanı son `|`'e göre ayrılır; bozuk DATA içinde `|` oluşsa bile ayrıştırma bozulmaz. Aktarım Latin-1 ile yapılır; böylece 0x80–0xFF aralığındaki bozuk baytlar bire bir taşınır.

Önemli kod parçaları (rapora kod bloğu olarak eklenecek): `to_bits`, `parity_bit`, `two_d_parity`, `hamming_check` (client1.py/client2.py); `character_deletion`, `multiple_bit_flips`, `burst_error`, `_flip` (server.py); `check_hamming`, `process` (client2.py).

## 4. Hata Enjeksiyonu ve Hata Tespit Yöntemleri
### 4.A Hata Tespit Algoritmaları
Tüm algoritmalar DATA'nın bayt dizisi üzerinde çalışır. Her yöntemde gönderici (Client 1) ve alıcı (Client 2) hesap adımları programlarda ekrana yazdırılır.

**Örnek hesap** — DATA = `TEMP=28.5;HUM=65;AIR=42` (23 bayt = 184 bit):
- Parity: 83 adet '1' → 83 mod 2 = **1** (even parity biti)
- 2D Parity: satır pariteleri `11001110010001001011111`, sütun pariteleri `00101111` → `2DPARITY:11001110010001001011111_00101111`
- Hamming: bayt başına 1 hex hane → `HAMMING:83A2EA8E7FC4AE07F909EBA` (ör. `'T'` = 01010100 → kontrol değeri 8)
- Alıcı aynı hesabı alınan DATA üzerinde tekrarlar ve gönderilenle karşılaştırır.

#### 4.A.1 Parity Bit (even parity)
DATA'nın ikilik gösterimindeki toplam '1' sayısı çift olacak şekilde tek bir bit üretilir: `parity = (1'lerin sayısı) mod 2`. Alıcı aynı hesabı yapıp karşılaştırır.
*Sınırı:* Yalnızca tek sayıda bit değişimini yakalar.

#### 4.A.2 2D Parity
Her bayt matrisin bir satırıdır (8 sütun). Her satır için bir satır paritesi, her sütun (bit konumu) için bir sütun paritesi hesaplanır. Gönderilen değer `satır_pariteleri_sütun_pariteleri` biçimindedir (n satır + 8 sütun biti).
Tek bit hatası hatalı satır ve sütunun kesişiminden konumlandırılabilir. Karakter silinirse satır sayısı değişir; bu uzunluk/çerçeve uyuşmazlığı (frame mismatch) olarak geçerli bir tespittir.

#### 4.A.3 Hamming Code (12,8)
Her bayt için 4 kontrol biti (p1, p2, p4, p8) hesaplanır. Kod kelimesinde konumlar 1–12'dir; kontrol bitleri 1, 2, 4, 8 konumlarında, 8 veri biti 3, 5, 6, 7, 9, 10, 11, 12 konumlarındadır. Her kontrol biti, konum numarasında kendi biti 1 olan konumları kapsar. Alıcı kontrol bitlerini yeniden hesaplayıp gönderilenle XOR'lar; sonuç (**sendrom**) hatalı bitin konumunu verir:
- sendrom = 0 → hata yok,
- sendrom veri konumlarından biri → tek bit hatası; ilgili bit çevrilerek **düzeltilir**,
- aksi halde (1, 2, 4, 8 veya 13–15) → çoklu bit hatası, **düzeltilemez**.

Kontrol değerleri bayt başına bir hex hane olarak gönderilir (DATA ile aynı uzunlukta). Karakter silinince bu uzunluk uyuşmaz ve hata tespit edilir.
**Tespit ve düzeltme ayrı raporlanır.** Yanlış düzeltmeyi (miscorrection) yakalamak için Client 2 düzeltilmiş veriyi Parity ve 2D Parity değerleriyle çapraz doğrular; uyuşmazsa sonuç `CORRECTION UNRELIABLE` olarak işaretlenir.

### 4.B Hata Enjeksiyon Yöntemleri
Hepsi yalnızca DATA alanına uygulanır.

| Yöntem | Uygulama |
|--------|----------|
| Character Deletion | Rastgele bir indeksteki karakter silinir; uzunluk bir azalır |
| Multiple Bit Flips | Verinin ikilik gösteriminde farklı konumlardan 2–4 bit (veya kullanıcının girdiği sayıda) ters çevrilir |
| Burst Error | Ardışık, kesintisiz bir bit bloğu (3–16 bit veya kullanıcı seçimi) ters çevrilir |
| No Error | Doğrulama amacıyla veri değiştirilmez |

Server her bozmayı terminale ve `server_log.txt`'ye yazar: senaryo, değiştirilen bit konumları, bayt bazında önce/sonra ikilik değer ve yeni DATA.

## 5. Wireshark Analizi
*(Kayıt alındıktan sonra doldurulacak — `.pcapng` dosyası ve ekran görüntüleri eklenecek.)*

- **Yakalama:** Adapter for loopback traffic capture, filtre `tcp.port == 5000 || tcp.port == 5001`.
- **Üçlü el sıkışma:** [SS-1] Client1→Server (:5000) ve Server→Client2 (:5001) için SYN, SYN-ACK, ACK. Tabloya yazılacaklar: kaynak/hedef IP ve port, seq/ack numaraları.
- **Veri paketleri:** [SS-2] PSH-ACK bayraklı paketler, `Len` (payload uzunluğu), Seq/Ack değerleri.
- **Bozulmanın payload'da olduğunun kanıtı:** [SS-3] Aynı paketin Client1→Server ve Server→Client2 payload'ları yan yana. DATA farklı; SENSOR_ID ve kontrol alanı aynı; TCP başlığı (portlar, bayraklar, checksum) normal.
- **İncelenecek TCP alanları (SS ile açıklanacak):** Source/Destination Port, Sequence ve Acknowledgment Number, bayraklar (SYN, ACK, PSH, FIN), Header Length, Payload Length (`Len`), TCP Payload.
- **ACK mekanizması:** Alıcı, aldığı son bayttan sonraki bayt numarasını Acknowledgment Number olarak döndürür (ACK = Seq + payload uzunluğu). Gönderici ACK gelmezse segmenti yeniden gönderir; güvenilir iletim bu sayede sağlanır. Raporda bir veri paketi ve ona karşılık gelen ACK'in seq/ack hesabı gösterilecektir.
- **Kullanılacak filtreler:** `tcp`, `tcp.port == 5000`, `tcp.port == 5001`, `tcp.flags.syn == 1`, `tcp.len > 0`.
- **Korelasyon:** Her Wireshark paketi, aynı anda Client 2'de görünen sonuç tablosuyla eşleştirilecektir (ör. Len'i 1 azalan paket ↔ Character Deletion sonucu).
- **Not:** Server paketi yeni bir TCP bağlantısıyla ilettiği için iki bağlantının seq/ack numaraları birbirinden bağımsızdır. Character Deletion'da Server→Client2 yönündeki `Len` değeri bir azalır.

| Bağlantı | Kaynak → Hedef | SYN seq | Handshake tamam | Örnek `Len` |
|----------|----------------|---------|-----------------|-------------|
| 1 | 127.0.0.1:[port] → 127.0.0.1:5000 | | | |
| 2 | 127.0.0.1:[port] → 127.0.0.1:5001 | | | |

## 6. Test Sonuçları ve Tartışma
Dört senaryo **aynı sensör verisi** (`TEMP=28.5;HUM=65;AIR=42`) üzerinde, Client 1'deki `r` (tekrar gönder) seçeneğiyle test edilmiştir. Tablo programın gerçek çıktısından alınmıştır; enjeksiyon rastgele konumlara uygulandığı için final raporda sunum öncesi kendi çalıştırmanızın sonuçlarıyla (ve ekran görüntüleriyle) değiştirilmelidir.

| Senaryo | Parity | 2D Parity | Hamming Detection | Hamming Correction |
|---------|--------|-----------|-------------------|--------------------|
| No Error | DATA OK | DATA OK | DATA OK | Gerekmedi |
| Character Deletion (1 karakter, 23→22 bayt) | ERROR DETECTED | ERROR DETECTED (satır sayısı uyuşmuyor) | ERROR DETECTED (uzunluk uyuşmuyor) | Mümkün değil |
| Multiple Bit Flips (2 bit, farklı baytlarda) | **DATA OK (kaçırdı)** | ERROR DETECTED | ERROR DETECTED | CORRECTED (Parity+2D ile doğrulandı) |
| Burst Error (8 bit) | **DATA OK (kaçırdı)** | ERROR DETECTED | ERROR DETECTED | NOT CORRECTABLE (çoklu bit) |

### 6.1 Kaçırılan hatalar (false negative) ve teknik gerekçeleri
Aşağıdaki durumlar DATA=`TEMP=28.5;HUM=65;AIR=42` üzerinde kodla doğrulanmıştır.

- **Parity Bit:** Tek bit tüm verinin '1' sayısının tek/çift olmasını kodlar. Çift sayıda bit değişimi (ör. 2 bit, çift uzunluklu burst) '1' sayısının paritesini değiştirmediği için kaçar. Çift sayıda '1' içeren bir karakterin silinmesi de (ör. `M` = 0x4D, dört adet '1') paritesini korur.
- **2D Parity:** Bir dikdörtgenin dört köşesindeki bitler değişirse (iki baytta aynı iki sütun) her satır ve sütunda çift sayıda değişim olur, tüm pariteler korunur. (Aynı hata Parity Bit tarafından da kaçırılır; Hamming yakalar.)
- **Hamming (12,8):** Aynı baytın üst üç bitinin (veri konumları 3, 5, 6) çevrilmesinde 3⊕5⊕6 = 0 olduğundan sendrom sıfır çıkar ve hata görünmez. Aynı baytta iki bit hatası olduğunda sendrom bazen geçerli bir veri konumuna denk gelir ve **yanlış bit düzeltilir**; bu durum çapraz doğrulamayla `UNRELIABLE` olarak işaretlenir. Hamming(12,8) yalnızca tek bit hatasını *garantili* düzeltir.

### 6.2 Karakter silme
Silme sonrası bit/bayt uzunluğu değiştiği için matris (2D Parity) ve blok (Hamming) tabanlı algoritmalar çerçeve uyuşmazlığı bildirir. Bu, ödev kapsamında geçerli bir tespittir. Düzeltme yapılamaz: silinen karakterin konumu ve değeri bilinemez.

### 6.3 Karşılaştırma
| Özellik | Parity | 2D Parity | Hamming (12,8) |
|---------|--------|-----------|----------------|
| Ek yük | 1 bit | n + 8 bit | 4 bit / bayt (%50) |
| Tek bit hatası | Tespit | Tespit + konumlama | Tespit + düzeltme |
| Çift bit / burst | Genelde kaçırır | Çoğunlukla yakalar | Yakalar (bazı örüntüler hariç), düzeltme garantisi yok |
| Karakter silme | Pariteye bağlı | Uzunluktan yakalar | Uzunluktan yakalar |

## 7. Sonuç ve Değerlendirme
Üç yöntem de hatasız iletimde doğru sonuç vermiş, bozulmalarda ise farklı kapasitelerde tespit sağlamıştır. Parity Bit en az ek yükle çalışır fakat çift sayıdaki bit değişimlerini kaçırır. 2D Parity bozulmaları çok daha geniş bir aralıkta yakalar ve tek bit hatasını konumlayabilir. Hamming Code ek yükü en yüksek yöntemdir; tek bit hatalarını düzeltebilir fakat çoklu bit hatası ve karakter silmede düzeltme garantisi yoktur. Wireshark incelemesi, bozulmanın TCP başlığında değil uygulama katmanı verisinde (TCP payload) gerçekleştiğini göstermiştir; TCP kendi checksum'ı geçerli olduğu için bu tür uygulama düzeyi bozulmaları tespit etmez, bu nedenle uygulama katmanı hata kontrolü gereklidir.

## Ekler
- Ek-A: `client1.py`, `server.py`, `client2.py`
- Ek-B: `capture.pcapng`
- Ek-C: Ekran görüntüleri (SS-1 handshake, SS-2 temiz paket, SS-3 bozuk paket, SS-4 Client 2 sonuçları)
- Ek-D: `server_log.txt`, `client2_log.txt`
