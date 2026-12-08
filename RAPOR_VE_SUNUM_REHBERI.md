# Rapor, Wireshark ve Canli Sunum Rehberi

Teslim: **13 Aralik 2026** (3 .py, .pcapng, ekran goruntuleri, 7 bolumluk rapor) - Sunum: **14-18 Aralik 2026**

> Rapor basliklari hocanin docx'inden alindi (bkz. rapor/RAPOR_TR.md ve rapor/REPORT_EN.md). Bolum 4'teki iskelet eski varsayimdir; gecerli olanlar rapor/ klasorundeki dosyalardir.

---
## 1. Canli sunum akisi (4 senaryo)
Hazirlik: Wireshark'ta **Adapter for loopback traffic capture** secili ve yakalama baslamis olmali. Filtre: `tcp.port == 5000 || tcp.port == 5001`

| # | Server menu | Beklenen Client 2 sonucu |
|---|-------------|--------------------------|
| 1 | `1` No Error | Uc yontem de DATA OK, Hamming Correction = NOT NEEDED |
| 2 | `2` Character Deletion | Parity: genelde ERROR; 2D Parity + Hamming: FRAME/LENGTH MISMATCH; duzeltme yok |
| 3 | `3` Multiple Bit Flips | 2D Parity + Hamming tespit eder; tek bayta bir bit dusen hatalar Hamming ile duzeltilir; Parity cift sayida bitte kacirir |
| 4 | `4` Burst Error | Burst uzunlugu cifte Parity kacirir; 2D Parity/Hamming yakalar; coklu bit -> NOT CORRECTABLE veya UNRELIABLE |

Sunumda sorulabilecek, hazir ornekler (Client 1'de `m` ile `TEMP=28.5;HUM=65;AIR=42` girin):
- **Parity kacirmasi:** Server `3`, bit sayisi **2** -> cift sayida bit degisir, toplam '1' sayisi ayni kalir, Parity "DATA OK" der.
- **Burst:** Server `4`, uzunluk **8** (cift) -> Parity kacirir.
- **Karakter silme + Parity kacirmasi:** Silinen karakterin '1' sayisi cift ise (ornek `M`=0x4D, 4 adet '1') Parity kacirir; 2D Parity ve Hamming uzunluktan yakalar. (Silme rastgele; tekrar deneyin.)

**Odev kurallarindan:** (a) farkli bozmalar **ayni sensor verisi** uzerinde denenmeli -> Client 1'de ilk gonderimden sonra `r` ile ayni DATA'yi tekrar gonderin; (b) hesaplama adimlari hem Client 1 hem Client 2'de gosterilmeli -> varsayilan olarak ekrana yazilir (`--quiet` ile gizlenir); (c) Wireshark'ta ayrica **Header Length**, **Payload Length (`Len`)**, **FIN** bayragi ve **ACK mekanizmasi** (ACK = Seq + payload uzunlugu) aciklanmali; ek filtre: `tcp.len > 0`.

## 2. Wireshark adimlari
1. Wireshark'i acin -> **Adapter for loopback traffic capture** -> yakalamayi baslatin (Npcap kurulu olmali).
2. Sirayla `client2.py`, `server.py`, `client1.py`'yi baslatin -> 3-way handshake'ler ayri ayri gorunur (Client1->Server :5000, Server->Client2 :5001).
3. 4 senaryoyu gonderin (hepsi tek kayitta olabilir).
4. Yakalamayi durdurup **File > Save As > .pcapng** kaydedin.
5. Ekran goruntuleri:
   - Handshake: filtre `tcp.flags.syn == 1` (SYN, SYN-ACK, ACK)
   - Temiz paket: bir paket sec -> alt panelde TCP Payload (SENSOR_ID|DATA|CONTROL)
   - Bozuk paket: Client1->Server (:5000) ile Server->Client2 (:5001) payload'larini **yan yana** gosterin (DATA farkli, SENSOR_ID ve CONTROL ayni)
   - Sag tik > Follow > TCP Stream
   - Client 2 tablo ciktilari (terminal)
6. Incelenecek alanlar: kaynak/hedef IP-port, Seq/Ack, flags (SYN/ACK/PSH), `Len` (payload uzunlugu), TCP Payload.
7. **Kanit:** Bozulma yalnizca TCP payload'inda; TCP basligi (port, seq, flags, checksum gecerli) normal kalir. Server paketi *yeni bir TCP baglantisi* ile ilettigi icin iki baglantinin seq/ack numaralari birbirinden bagimsizdir - raporda belirtin. Deletion durumunda `Len` degeri 1 azalir.

## 3. Raporda aciklanacak teknik gerekceler (false negative)
Asagidaki ornekler kodla dogrulandi (DATA=`TEMP=28.5;HUM=65;AIR=42`):

| Algoritma | Kacirdigi hata | Neden |
|-----------|----------------|-------|
| Parity Bit | Cift sayida bit cevirme / cift uzunluklu burst / '1' sayisi cift olan karakterin silinmesi | Tek bir bit tum veri icin yalnizca '1' sayisinin tek/cift olmasini kodlar; cift sayida degisim bunu degistirmez |
| 2D Parity | Bir dikdortgenin 4 kosesi: iki baytta ayni iki sutundaki bitler (ornek `TE`..: byte0 ve byte1'in alt 2 biti) | Her satir ve sutunda cift sayida degisim olur, tum pariteler korunur. (Parity de kacirir; Hamming yakalar) |
| Hamming(12,8) | Ayni bayttaki ust 3 bitin (veri konumlari 3,5,6) cevrilmesi | 3 XOR 5 XOR 6 = 0 -> sendrom 0, hata gorunmez. Ayrica ayni bayttaki 2 bit hatasi yanlis konuma "duzeltme" yapabilir (miscorrection); Client 2 bunu Parity + 2D Parity capraz kontroluyle "UNRELIABLE" olarak isaretler |

Dogrulama kodu (isteyen calistirabilir):
```python
import client2 as c
d = b"TEMP=28.5;HUM=65;AIR=42"
x = bytearray(d); x[0] ^= 0b11100000                     # Hamming kacirir
y = bytearray(d); y[0] ^= 0b11; y[1] ^= 0b11             # Parity + 2D Parity kacirir
print(c.hamming_code(bytes(x)) == c.hamming_code(d))      # True
print(c.two_d_parity(bytes(y)) == c.two_d_parity(d))      # True
```

## 4. Rapor iskeleti (7 bolum - varsayim)
1. **Giris ve amac** - IoT senaryosu, hata tespit/dogrulama ihtiyaci, grubun atanan yontemleri
2. **Sistem mimarisi** - 3 program, portlar, paket formati, cerceveleme (`\n`), akis diyagrami (Client1 -> Server -> Client2)
3. **Hata tespit algoritmalari** - Parity, 2D Parity, Hamming(12,8): calisma mantigi, ornek hesap
4. **Hata enjeksiyon yontemleri** - Character Deletion, Multiple Bit Flips, Burst Error: uygulama ve log ornekleri
5. **Wireshark analizi** - handshake, IP/port, seq/ack, flags, payload; bozulmanin payload'da oldugu kaniti
6. **Test sonuclari ve tartisma** - 4 senaryo x 3 yontem tablosu; false negative ornekleri ve gerekceleri (bolum 3)
7. **Sonuc** - karsilastirma, siniflar (tespit vs duzeltme), cikarimlar; ekler: kod, .pcapng, ekran goruntuleri

Sonuc tablosu icin sablon (Client 2 ciktilarindan doldurun):

| Senaryo | Parity | 2D Parity | Hamming Detection | Hamming Correction |
|---------|--------|-----------|-------------------|--------------------|
| No Error | | | | |
| Character Deletion | | | | |
| Multiple Bit Flips | | | | |
| Burst Error | | | | |

## 5. Teslim kontrol listesi
- [ ] client1.py, server.py, client2.py
- [ ] .pcapng (loopback, iki baglanti da icinde)
- [ ] SS: 3-way handshake, temiz paket, bozuk paket, Client 2 sonuclari
- [ ] 7 bolumluk rapor (13 Aralik 2026)
- [ ] Sunum oncesi 4 senaryonun uc programla provasi
