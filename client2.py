"""
Client 2 - Monitoring Center
----------------------------
Server'dan gelen paketi ayristirir, DATA uzerinden Parity Bit, 2D Parity ve
Hamming Code'u yeniden hesaplar, Client 1'in gonderdigi kontrol degerleriyle
karsilastirir ve sonucu tablo halinde gosterir.
Hamming icin TESPIT (detection) ve DUZELTME (correction) ayri raporlanir.

Calistirma sirasi: client2.py -> server.py -> client1.py
"""
import datetime
import socket
import sys

HOST = "127.0.0.1"
PORT = 5001
LOG_FILE = "client2_log.txt"
QUIET = "--quiet" in sys.argv   # hesaplama adimlarini gizler, yalnizca sonuc tablosu

try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass


# --------------------------------------------------------------------------
# Algoritmalar (client1.py ile ayni mantik)
# --------------------------------------------------------------------------
def to_bits(data: bytes) -> str:
    return "".join(f"{b:08b}" for b in data)


def parity_bit(data: bytes) -> str:
    return str(to_bits(data).count("1") % 2)


def two_d_parity(data: bytes) -> str:
    rows = "".join(str(bin(b).count("1") % 2) for b in data)
    cols = "".join(str(sum((b >> (7 - c)) & 1 for b in data) % 2) for c in range(8))
    return f"{rows}_{cols}"


DATA_POS = [3, 5, 6, 7, 9, 10, 11, 12]  # Hamming(12,8) veri bit konumlari (MSB->LSB)


def hamming_check(byte: int) -> int:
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
    return "".join(f"{hamming_check(b):X}" for b in data)


# --------------------------------------------------------------------------
# Analiz fonksiyonlari
# --------------------------------------------------------------------------
def check_parity(data: bytes, sent: str):
    comp = parity_bit(data)
    ok = comp == sent
    return ok, comp, ""


def check_2d(data: bytes, sent: str):
    comp = two_d_parity(data)
    if sent.count("_") != 1:
        return False, comp, "gelen 2D Parity formati hatali"
    s_rows, s_cols = sent.split("_")
    c_rows, c_cols = comp.split("_")
    if len(s_rows) != len(c_rows):
        return False, comp, (f"FRAME/LENGTH MISMATCH: gonderilen {len(s_rows)} satir, "
                             f"alinan {len(c_rows)} satir")
    bad_rows = [i for i, (a, b) in enumerate(zip(s_rows, c_rows)) if a != b]
    bad_cols = [i for i, (a, b) in enumerate(zip(s_cols, c_cols)) if a != b]
    if not bad_rows and not bad_cols:
        return True, comp, ""
    detail = f"hatali satirlar(byte): {bad_rows}, hatali sutunlar(bit, MSB=0): {bad_cols}"
    if len(bad_rows) == 1 and len(bad_cols) == 1:
        detail += f" -> tek bit hatasi: byte {bad_rows[0]}, bit {bad_cols[0]}"
    return False, comp, detail


def check_hamming(data: bytes, sent: str):
    """Dondurur: dict(ok, comp, detail, corr_status, corrected)"""
    comp = hamming_code(data)
    res = {"ok": comp == sent, "comp": comp, "detail": "",
           "corr_status": "NOT NEEDED", "corrected": None}
    if res["ok"]:
        return res
    if len(sent) != len(data):
        res["detail"] = (f"FRAME/LENGTH MISMATCH: gonderilen {len(sent)} kontrol hanesi, "
                         f"alinan {len(data)} bayt")
        res["corr_status"] = "NOT POSSIBLE (uzunluk uyusmazligi)"
        return res

    fixed = bytearray(data)
    bad, fixes, uncorrectable = [], [], []
    for i, (b, c) in enumerate(zip(data, sent)):
        try:
            syndrome = hamming_check(b) ^ int(c, 16)
        except ValueError:
            uncorrectable.append(i)
            bad.append(i)
            continue
        if syndrome == 0:
            continue
        bad.append(i)
        if syndrome in DATA_POS:            # tek bitlik veri hatasi -> duzelt
            bit = 7 - DATA_POS.index(syndrome)
            fixed[i] ^= 1 << bit
            fixes.append((i, bit))
        else:                               # kontrol biti konumu/gecersiz -> coklu hata
            uncorrectable.append(i)
    res["detail"] = f"sendrom != 0 olan byte indeksleri: {bad}"

    if uncorrectable:
        res["corr_status"] = f"NOT CORRECTABLE (coklu bit hatasi, byte {uncorrectable})"
        return res

    fixed = bytes(fixed)
    res["corrected"] = fixed
    fix_txt = ", ".join(f"byte {i}/bit {b}" for i, b in fixes)
    # Capraz dogrulama: duzeltilmis veri, Client 1'in Parity ve 2D Parity degerleriyle uyusuyor mu?
    return res | {"fix_txt": fix_txt, "fixed": fixed}


def calculation_steps(data: bytes, ctrl: dict) -> list[str]:
    """Alici tarafi yeniden hesaplama adimlari (ekranda gosterilir)."""
    ones = to_bits(data).count("1")
    out = ["--- [1] PARITY BIT (even) ---",
           f"  alinan DATA: toplam bit = {len(data) * 8}, '1' sayisi = {ones}",
           f"  hesaplanan = {ones % 2} | gonderilen = {ctrl['PARITY']}"]

    rows, cols = two_d_parity(data).split("_")
    s_rows, _, s_cols = ctrl["2DPARITY"].partition("_")
    out += ["", "--- [2] 2D PARITY ---",
            "  idx char  bit7..bit0  satir(hesap) satir(gonderilen)"]
    for i, b in enumerate(data):
        sent = s_rows[i] if i < len(s_rows) else "-"
        mark = "" if sent == rows[i] else "   <-- FARKLI"
        out.append(f"  {i:>3} {chr(b)!r:<5} {b:08b}  {rows[i]:^12} {sent:^17}{mark}")
    for i in range(len(data), len(s_rows)):
        out.append(f"  {i:>3} (alinmadi - gonderilende var)               {s_rows[i]:^17}   <-- FARKLI")
    out.append(f"  sutun hesap      : {cols}")
    out.append(f"  sutun gonderilen : {s_cols}")

    out += ["", "--- [3] HAMMING (12,8) ---",
            "  idx char  veri       gonderilen hesaplanan sendrom  durum"]
    sent_h = ctrl["HAMMING"]
    for i, b in enumerate(data):
        calc = hamming_check(b)
        try:
            sent = int(sent_h[i], 16)
        except (IndexError, ValueError):
            out.append(f"  {i:>3} {chr(b)!r:<5} {b:08b}  {'-':^10} {calc:^9X} {'-':^7}  FARKLI (gonderilende yok)")
            continue
        syn = calc ^ sent
        if syn == 0:
            state = "OK"
        elif syn in DATA_POS:
            state = f"TEK BIT HATASI -> bit{7 - DATA_POS.index(syn)} duzeltilebilir"
        else:
            state = "COKLU BIT HATASI (duzeltilemez)"
        out.append(f"  {i:>3} {chr(b)!r:<5} {b:08b}  {sent:^10X} {calc:^9X} {syn:^7}  {state}")
    for i in range(len(data), len(sent_h)):
        out.append(f"  {i:>3} (alinmadi - gonderilende var)   {sent_h[i]:^10}   <-- FARKLI")
    out.append("")
    return out


# --------------------------------------------------------------------------
# Cikti
# --------------------------------------------------------------------------
def short(s: str, n: int = 26) -> str:
    return s if len(s) <= n else s[: n - 3] + "..."


def verdict(ok: bool) -> str:
    return "DATA OK" if ok else "ERROR DETECTED"


def process(line: bytes, addr) -> None:
    out = []
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    out.append("")
    out.append(f"=== [{ts}] Paket alindi (kaynak {addr[0]}:{addr[1]}, {len(line) + 1} bayt) ===")

    s = line.decode("latin-1")
    if s.count("|") < 2:
        out.append(f"! Gecersiz paket: {line!r}")
        emit(out)
        return
    sensor_id, rest = s.split("|", 1)
    data_str, control = rest.rsplit("|", 1)
    data = data_str.encode("latin-1")
    ctrl = {}
    for part in control.split(";"):
        k, _, v = part.partition(":")
        ctrl[k] = v
    if not all(k in ctrl for k in ("PARITY", "2DPARITY", "HAMMING")):
        out.append(f"! Kontrol alani eksik/hatali: {control!r}")
        emit(out)
        return

    out.append(f"SENSOR_ID : {sensor_id}")
    out.append(f"DATA      : {data_str!r}  (uzunluk {len(data)} bayt)")
    out.append(f"CONTROL   : {control}")
    out.append("")

    if not QUIET:
        out += calculation_steps(data, ctrl)

    p_ok, p_comp, _ = check_parity(data, ctrl["PARITY"])
    d_ok, d_comp, d_detail = check_2d(data, ctrl["2DPARITY"])
    h = check_hamming(data, ctrl["HAMMING"])

    rows = [
        ("Method", "Sent (Client1)", "Recomputed (Client2)", "Result"),
        ("Parity Bit", ctrl["PARITY"], p_comp, verdict(p_ok)),
        ("2D Parity", short(ctrl["2DPARITY"]), short(d_comp), verdict(d_ok)),
        ("Hamming Detection", short(ctrl["HAMMING"]), short(h["comp"]), verdict(h["ok"])),
    ]
    # Hamming duzeltme sonucu
    corr_status = h["corr_status"]
    corrected = h["corrected"]
    if corrected is not None and not h["ok"]:
        # Capraz dogrulama
        consistent = (parity_bit(corrected) == ctrl["PARITY"]
                      and two_d_parity(corrected) == ctrl["2DPARITY"])
        corr_status = ("CORRECTED (Parity + 2D Parity ile dogrulandi)" if consistent
                       else "CORRECTION UNRELIABLE (yanlis duzeltme olasi)")
    rows.append(("Hamming Correction", "-", "-", corr_status))

    w = [max(len(r[i]) for r in rows) for i in range(4)]
    sep = "+" + "+".join("-" * (x + 2) for x in w) + "+"
    out.append(sep)
    for n, r in enumerate(rows):
        out.append("| " + " | ".join(r[i].ljust(w[i]) for i in range(4)) + " |")
        if n == 0:
            out.append(sep)
    out.append(sep)

    if not d_ok and d_detail:
        out.append(f"2D Parity detay : {d_detail}")
    if not h["ok"] and h["detail"]:
        out.append(f"Hamming detay   : {h['detail']}")
    if corrected is not None and not h["ok"]:
        out.append(f"Hamming duzeltme: {h.get('fix_txt', '')}")
        out.append(f"Duzeltilmis DATA: {corrected.decode('latin-1')!r}")

    overall = "DATA OK" if (p_ok and d_ok and h["ok"]) else "DATA CORRUPTED"
    out.append(f"GENEL SONUC     : {overall}")
    if not p_ok or not d_ok or not h["ok"]:
        missed = [n for n, ok in (("Parity Bit", p_ok), ("2D Parity", d_ok), ("Hamming", h["ok"])) if ok]
        if missed:
            out.append(f"Dikkat: {', '.join(missed)} hatayi YAKALAYAMADI (false negative).")
    emit(out)


def emit(lines) -> None:
    text = "\n".join(lines)
    print(text)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(1)
    print(f"[Client2] Server bekleniyor: {HOST}:{PORT}")
    try:
        while True:
            conn, addr = srv.accept()
            print(f"[Client2] Server baglandi: {addr[0]}:{addr[1]}")
            buf = b""
            with conn:
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        print("[Client2] Server baglantiyi kapatti.")
                        break
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        process(line, addr)
    except KeyboardInterrupt:
        print("\n[Client2] Kapatiliyor.")
    finally:
        srv.close()


if __name__ == "__main__":
    main()
