"""
Server - IoT Gateway & Error Injector
-------------------------------------
Client 1'den gelen paketi ayristirir, yalnizca DATA alanini bozar
(SENSOR_ID ve kontrol bilgisine dokunmaz), bozmayi loglar ve paketi Client 2'ye iletir.

Senaryolar (menu):
  1) No Error            - veri degismeden iletilir
  2) Character Deletion  - DATA'dan rastgele bir karakter silinir
  3) Multiple Bit Flips  - DATA'nin binary halinde farkli konumlarda birden fazla bit ters cevrilir
  4) Burst Error         - ardisik bit blogu (kesintisiz segment) ters cevrilir

Baglantilar:
  Client 1 --TCP--> Server (dinler: 127.0.0.1:5000)
  Server   --TCP--> Client 2 (baglanir: 127.0.0.1:5001)
"""
import datetime
import random
import socket
import sys

HOST = "127.0.0.1"
LISTEN_PORT = 5000      # Client 1 buraya baglanir
CLIENT2_PORT = 5001     # Client 2 burada dinler
LOG_FILE = "server_log.txt"
NEWLINE = 0x0A          # cerceveleme karakteri; bozma sonucu bu bayt uretilmemeli

try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass


def log(msg: str = "") -> None:
    print(msg)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


# --------------------------------------------------------------------------
# Hata enjeksiyon fonksiyonlari: (yeni_bytes, aciklama) dondurur
# --------------------------------------------------------------------------
def _flip(data: bytes, positions) -> bytes:
    """Global bit konumlarini (MSB-first, 0 tabanli) ters cevirir."""
    out = bytearray(data)
    for p in positions:
        out[p // 8] ^= 1 << (7 - (p % 8))
    return bytes(out)


def _bit_diff(old: bytes, new: bytes) -> str:
    lines = [
        f"    byte[{i}] {a:08b} -> {b:08b}  ({chr(a)!r} -> {chr(b)!r})"
        for i, (a, b) in enumerate(zip(old, new)) if a != b
    ]
    return "\n".join(lines)


def no_error(data: bytes):
    return data, "Hata enjekte edilmedi."


def character_deletion(data: bytes):
    if not data:
        return data, "DATA bos, silinecek karakter yok."
    i = random.randrange(len(data))
    new = data[:i] + data[i + 1:]
    return new, f"index {i} konumundaki {chr(data[i])!r} karakteri silindi " \
                f"(uzunluk {len(data)} -> {len(new)})."


def multiple_bit_flips(data: bytes, n: int | None = None):
    total = len(data) * 8
    if total < 2:
        return data, "DATA cok kisa, bit cevirme yapilamadi."
    n = max(2, min(n if n else random.randint(2, 4), total))
    for _ in range(1000):
        positions = sorted(random.sample(range(total), n))
        new = _flip(data, positions)
        if NEWLINE not in new:
            return new, (f"{n} farkli bit ters cevrildi, global bit konumlari "
                         f"(MSB-first): {positions}\n{_bit_diff(data, new)}")
    return data, "Uygun bozma bulunamadi (cerceveleme korundu)."


def burst_error(data: bytes, length: int | None = None):
    total = len(data) * 8
    if total < 2:
        return data, "DATA cok kisa, burst uygulanamadi."
    length = max(2, min(length if length else random.randint(min(3, total), min(16, total)), total))
    for _ in range(1000):
        start = random.randrange(total - length + 1)
        positions = range(start, start + length)
        new = _flip(data, positions)
        if NEWLINE not in new:
            return new, (f"{length} bitlik ardisik blok bozuldu: bit {start}..{start + length - 1} "
                         f"(MSB-first)\n{_bit_diff(data, new)}")
    return data, "Uygun bozma bulunamadi (cerceveleme korundu)."


# --------------------------------------------------------------------------
# Yardimcilar
# --------------------------------------------------------------------------
def ask_int(prompt: str) -> int | None:
    s = input(prompt).strip()
    return int(s) if s.isdigit() and int(s) > 0 else None


def choose_scenario(data: bytes):
    print("\n--- Hata Enjeksiyon Menusu ---")
    print(" 1) No Error")
    print(" 2) Character Deletion")
    print(" 3) Multiple Bit Flips")
    print(" 4) Burst Error")
    print(" q) Server'i kapat")
    while True:
        c = input("Secim > ").strip().lower()
        if c == "1":
            return "No Error", *no_error(data)
        if c == "2":
            return "Character Deletion", *character_deletion(data)
        if c == "3":
            n = ask_int("  Cevrilecek bit sayisi [Enter=rastgele 2-4]: ")
            return "Multiple Bit Flips", *multiple_bit_flips(data, n)
        if c == "4":
            n = ask_int("  Burst uzunlugu (bit) [Enter=rastgele 3-16]: ")
            return "Burst Error", *burst_error(data, n)
        if c == "q":
            raise KeyboardInterrupt
        print("  ! Gecersiz secim.")


def parse_packet(line: bytes):
    """SENSOR_ID|DATA|CONTROL -> DATA '|' icerse bile dogru ayrilir."""
    s = line.decode("latin-1")
    if s.count("|") < 2:
        return None
    sensor_id, rest = s.split("|", 1)
    data, control = rest.rsplit("|", 1)
    return sensor_id, data.encode("latin-1"), control


def connect_client2() -> socket.socket:
    while True:
        try:
            s = socket.create_connection((HOST, CLIENT2_PORT))
            log(f"[Server] Client 2'ye baglandi: {HOST}:{CLIENT2_PORT}")
            return s
        except OSError:
            print("[Server] Client 2 hazir degil, 2 sn sonra tekrar denenecek "
                  "(once client2.py'yi baslatin)...")
            import time
            time.sleep(2)


def forward(c2: socket.socket, payload: bytes) -> socket.socket:
    try:
        c2.sendall(payload)
        return c2
    except OSError:
        log("[Server] Client 2 baglantisi koptu, yeniden baglaniliyor...")
        c2 = connect_client2()
        c2.sendall(payload)
        return c2


# --------------------------------------------------------------------------
def main():
    c2 = connect_client2()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, LISTEN_PORT))
    srv.listen(1)
    log(f"[Server] Client 1 bekleniyor: {HOST}:{LISTEN_PORT}")

    try:
        while True:
            conn, addr = srv.accept()
            log(f"[Server] Client 1 baglandi: {addr[0]}:{addr[1]}")
            buf = b""
            with conn:
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        log("[Server] Client 1 baglantiyi kapatti.")
                        break
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        parsed = parse_packet(line)
                        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        log(f"\n=== [{ts}] Yeni paket ===")
                        if parsed is None:
                            log(f"[Server] Gecersiz paket atlandi: {line!r}")
                            continue
                        sensor_id, data, control = parsed
                        log(f"SENSOR_ID : {sensor_id}")
                        log(f"DATA      : {data.decode('latin-1')!r}")
                        log(f"CONTROL   : {control}")

                        name, new_data, info = choose_scenario(data)
                        log(f"Senaryo   : {name}")
                        log(f"Islem     : {info}")
                        log(f"DATA (yeni): {new_data.decode('latin-1')!r}")

                        out = (f"{sensor_id}|".encode("latin-1") + new_data
                               + f"|{control}".encode("latin-1") + b"\n")
                        c2 = forward(c2, out)
                        log("[Server] Paket Client 2'ye iletildi.")
    except KeyboardInterrupt:
        log("\n[Server] Kapatiliyor.")
    finally:
        srv.close()
        c2.close()


if __name__ == "__main__":
    main()
