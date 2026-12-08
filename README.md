# Data Communications Project - IoT Veri Iletim Sistemi

Python 3.10+ (yalnizca standart kutuphane). Uc bagimsiz program, hepsi 127.0.0.1 uzerinde.

| Dosya | Rol | Port |
|-------|-----|------|
| `client1.py` | IoT sensor dugumu: DATA uretir, Parity / 2D Parity / Hamming hesaplar | Server:5000'e baglanir |
| `server.py`  | Gateway + hata enjektoru (No Error, Character Deletion, Multiple Bit Flips, Burst Error) | 5000'de dinler, Client2:5001'e baglanir |
| `client2.py` | Izleme merkezi: 3 algoritmayi yeniden hesaplar, karsilastirma tablosu basar | 5001'de dinler |

## Calistirma (3 ayri terminal, bu sirayla)
```
python client2.py
python server.py
python client1.py            # istege bagli: python client1.py SENSOR02
```
- Client 1: `Enter` = rastgele sensor verisi, `r` = AYNI veriyi tekrar gonder (her bozmayi ayni veriyle test etmek icin), `m` = elle DATA, `q` = cikis.
- `--quiet`: `python client1.py --quiet` / `python client2.py --quiet` hesaplama adimlarini gizler (varsayilan: gosterilir; odev bunu ister).
- Server: her paket icin menuden senaryo secilir (1-4). 3 ve 4'te sayi/uzunluk girilebilir (Enter = rastgele).
- Loglar: `server_log.txt` (enjekte edilen bozma), `client2_log.txt` (sonuc tablolari).

## Paket formati
`SENSOR_ID|DATA|PARITY:<b>;2DPARITY:<satirlar>_<sutunlar>;HAMMING:<hex>\n`
- `\n` = TCP cerceveleme. Kontrol degerleri yalnizca DATA uzerinden hesaplanir; server yalnizca DATA'yi bozar.
- Parity: even parity, tum bitler uzerinden.
- 2D Parity: her bayt bir satir (8 bit); satir ve sutun pariteleri.
- Hamming: bayt basina Hamming(12,8), 4 kontrol biti -> 1 hex hane. Client 2 sendromdan tek bit hatasini duzeltir,
  sonra duzeltmeyi Parity + 2D Parity ile capraz dogrular.

## Wireshark
- Arayuz: **Adapter for loopback traffic capture**
- Filtre: `tcp.port == 5000 || tcp.port == 5001`  |  El sikisma: `tcp.flags.syn == 1`
- Payload: sag tik > Follow > TCP Stream (bozulma TCP basliginda degil, payload'da gorulur).
- Kaydi `.pcapng` olarak kaydedin.

## Demo ipuclari
- Parity'nin hatayi kacirmasi: Multiple Bit Flips'te **cift** sayi (ornek 2) girin -> toplam '1' sayisi degismez.
- Character Deletion: 2D Parity ve Hamming "FRAME/LENGTH MISMATCH" verir (gecerli tespit).
