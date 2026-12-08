"""
Client 1 - IoT Sensor Node
--------------------------
Sensor verisi (DATA) uretir, DATA uzerinden 3 hata tespit kodunu hesaplar
(Parity Bit, 2D Parity, Hamming Code) ve paketi Server'a (TCP) gonderir.

Paket formati (sonuna '\\n' eklenir -> TCP akisinda cerceveleme):
    SENSOR_ID|DATA|PARITY:<b>;2DPARITY:<satirlar>_<sutunlar>;HAMMING:<hex...>

Calistirma sirasi: client2.py -> server.py -> client1.py
"""
import random
import socket
import sys
import time

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5000
SENSOR_ID = "SENSOR01"

try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass


# --------------------------------------------------------------------------
# Hata tespit algoritmalari (yalnizca DATA uzerinden)
# --------------------------------------------------------------------------
def to_bits(data: bytes) -> str:
    """Veriyi ikilik (binary) string'e cevirir: her bayt 8 bit, MSB once."""
    return "".join(f"{b:08b}" for b in data)


def parity_bit(data: bytes) -> str:
    """Even (cift) eslik biti: toplam '1' sayisi cift olacak sekilde uretilir."""
    return str(to_bits(data).count("1") % 2)


def two_d_parity(data: bytes) -> str:
    """
    2D Parity: her bayt bir SATIR (8 sutun/bit). Her satir icin eslik biti
    (satir paritesi) ve her sutun icin eslik biti (sutun paritesi) hesaplanir.
    Cikti: '<satir_pariteleri>_<sutun_pariteleri>'  (ornek: '0110_10010110')
    """
    rows = "".join(str(bin(b).count("1") % 2) for b in data)
    cols = "".join(str(sum((b >> (7 - c)) & 1 for b in data) % 2) for c in range(8))
    return f"{rows}_{cols}"


# Hamming(12,8): her bayt icin 4 kontrol biti. Kod kelimesi konumlari 1..12;
# kontrol bitleri 1,2,4,8 konumlarinda, veri bitleri (MSB->LSB) asagidaki konumlarda.
DATA_POS = [3, 5, 6, 7, 9, 10, 11, 12]


def hamming_check(byte: int) -> int:
    """Tek bir bayt icin 4 bitlik Hamming kontrol degerini (p1,p2,p4,p8) uretir."""
    code = [0] * 13
    for i, pos in enumerate(DATA_POS):
        code[pos] = (byte >> (7 - i)) & 1
    chk = 0
    for k, p in enumerate((1, 2, 4, 8)):
        bit = 0
        for j in range(1, 13):
            if j & p:
                bit ^= code[j]
        chk |= bit << k
    return chk


def hamming_code(data: bytes) -> str:
    """Her bayt icin 1 hex hane (4 kontrol biti) -> DATA ile ayni uzunlukta string."""
    return "".join(f"{hamming_check(b):X}" for b in data)


def hamming_codeword(byte: int) -> str:
    """12 bitlik kod kelimesi, konum 1..12 soldan saga (p1 p2 d1 p4 d2 d3 d4 p8 d5 d6 d7 d8)."""
    code = [0] * 13
    for i, pos in enumerate(DATA_POS):
        code[pos] = (byte >> (7 - i)) & 1
    chk = hamming_check(byte)
    for k, p in enumerate((1, 2, 4, 8)):
        code[p] = (chk >> k) & 1
    return "".join(str(code[j]) for j in range(1, 13))


def calculation_steps(data: bytes) -> list[str]:
    """Gonderici tarafi hesaplama adimlari (ekranda gosterilir)."""
    ones = to_bits(data).count("1")
    out = ["", "--- [1] PARITY BIT (even) ---",
           f"  toplam bit = {len(data) * 8}, '1' sayisi = {ones}",
           f"  parity = {ones} mod 2 = {ones % 2}"]
    rows, cols = two_d_parity(data).split("_")
    out += ["", "--- [2] 2D PARITY (satir = bayt, sutun = bit konumu) ---",
            "  idx char  bit7..bit0  satir_parity"]
    for i, b in enumerate(data):
        out.append(f"  {i:>3} {chr(b)!r:<5} {b:08b}  {rows[i]}")
    out.append(f"  sutun_parity    {cols}")
    out += ["", "--- [3] HAMMING (12,8) - her bayt icin 4 kontrol biti ---",
            "  idx char  veri       kod kelimesi(konum1..12)  kontrol(p8 p4 p2 p1)  hex"]
    for i, b in enumerate(data):
        c = hamming_check(b)
        out.append(f"  {i:>3} {chr(b)!r:<5} {b:08b}   {hamming_codeword(b)}"
                   f"              {c:04b}                 {c:X}")
    return out


# --------------------------------------------------------------------------
# Paketleme
# --------------------------------------------------------------------------
def build_packet(sensor_id: str, data: str) -> str:
    raw = data.encode("ascii")
    control = (
        f"PARITY:{parity_bit(raw)};"
        f"2DPARITY:{two_d_parity(raw)};"
        f"HAMMING:{hamming_code(raw)}"
    )
    return f"{sensor_id}|{data}|{control}"


def random_sensor_data() -> str:
    temp = round(random.uniform(18.0, 35.0), 1)
    hum = random.randint(30, 90)
    air = random.randint(10, 150)
    return f"TEMP={temp};HUM={hum};AIR={air}"


def ask_manual_data() -> str | None:
    while True:
        s = input("DATA gir (ornek TEMP=28.5;HUM=65;AIR=42) [bos=iptal]: ").strip()
        if not s:
            return None
        if not s.isascii() or "|" in s or "\n" in s or "\r" in s:
            print("  ! Yalnizca ASCII olmali; '|' ve satir sonu icermemeli.")
            continue
        return s


def connect() -> socket.socket:
    while True:
        try:
            s = socket.create_connection((SERVER_HOST, SERVER_PORT))
            print(f"[Client1] Server'a baglandi: {SERVER_HOST}:{SERVER_PORT}")
            return s
        except OSError:
            print("[Client1] Server hazir degil, 2 sn sonra tekrar denenecek "
                  "(once client2.py, sonra server.py baslatin)...")
            time.sleep(2)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quiet = "--quiet" in sys.argv          # hesaplama adimlarini gizler
    sensor_id = args[0] if args else SENSOR_ID
    sock = connect()
    last_data = None
    try:
        while True:
            choice = input("\n[Enter]=rastgele sensor verisi | [r]=AYNI veriyi tekrar gonder | "
                           "[m]=elle DATA | [q]=cikis > ").strip().lower()
            if choice == "q":
                break
            if choice == "r":
                if last_data is None:
                    print("  ! Henuz gonderilmis veri yok.")
                    continue
                data = last_data
            elif choice == "m":
                data = ask_manual_data()
                if data is None:
                    continue
            else:
                data = random_sensor_data()
            last_data = data

            if not quiet:
                print(f"[Client1] DATA = {data!r}")
                print("\n".join(calculation_steps(data.encode("ascii"))))
            packet = build_packet(sensor_id, data)
            sock.sendall(packet.encode("ascii") + b"\n")
            print(f"\n[Client1] Gonderilen paket ({len(packet) + 1} bayt):\n  {packet}")
    except (KeyboardInterrupt, EOFError):
        pass
    except OSError as e:
        print(f"[Client1] Baglanti hatasi: {e}")
    finally:
        sock.close()
        print("[Client1] Kapandi.")


if __name__ == "__main__":
    main()
