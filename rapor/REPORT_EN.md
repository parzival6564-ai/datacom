# Data Transmission, Error Detection, and Packet Analysis with Wireshark in IoT Sensor Networks

**Data Communications Course Project Report**

| Student No | Name |
|------------|------|
| 2310213025 | Ahmet Selçuk Kayci |
| 2310213055 | Seyhan Ali Etdöğer |
| 2310213067 | Muhammet Emin Karaman |

Group Name: ESS Quest   Date: December 2026

**Assigned scenario** — Error injection: Character Deletion, Multiple Bit Flips, Burst Error. Error detection: Parity Bit, 2D Parity, Hamming Code.

@@pagebreak

## 1. Project Objective and Assigned Scenario
The objective of this project is to transmit sensor data from an IoT environment over a network, detect data corruptions that may occur during transmission, and analyze the network traffic. The system consists of three independent programs developed with Python socket programming (TCP): Client 1 (IoT sensor node), Server (gateway and error injector) and Client 2 (monitoring center). In IoT sensor networks, measurements such as temperature, humidity and air quality are forwarded through a gateway to a central monitoring system; corruptions on this path directly affect the reliability of the data.

Assigned scenario:
- Error injection (Server): Character Deletion, Multiple Bit Flips, Burst Error (plus a No Error option for verification)
- Error detection (Client 1 and Client 2): Parity Bit, 2D Parity, Hamming Code

The network traffic was captured with Wireshark; the two TCP connections, the three-way handshake, the packet structure and the reflection of the corruption in the network traffic were examined.

## 2. System Architecture
Three independent Python programs (standard library only, `socket`) run on the same computer at 127.0.0.1 and communicate over two separate TCP connections:

```
client1.py  --TCP :5000-->  server.py  --TCP :5001-->  client2.py
(IoT sensor)             (gateway + error injector)   (monitoring center)
```

| Program | Responsibility |
|---------|----------------|
| client1.py | Generates the sensor data (DATA) or takes it from the user; computes the Parity, 2D Parity and Hamming control values over DATA only and sends the packet to the Server |
| server.py | Parses the packet; corrupts only the DATA field according to the selected scenario without touching SENSOR_ID or the control information; prints and logs the operation (server_log.txt) and forwards the packet to Client 2 |
| client2.py | Recomputes the three algorithms over the received DATA, compares them with the control values sent by Client 1 and shows the result per method as a table |

Packet format (combined):

```
SENSOR_ID|DATA|PARITY:<b>;2DPARITY:<rows>_<columns>;HAMMING:<hex>\n
SENSOR01|TEMP=28.5;HUM=65;AIR=42|PARITY:1;2DPARITY:11001110010001001011111_00101111;HAMMING:83A2EA8E7FC4AE07F909EBA
```

## 3. Implementation
**Connection structure.** client2.py listens on port 5001; server.py first connects to Client 2 and then waits for Client 1 on port 5000; client1.py connects to the Server. Start order: client2, server, client1.

**Client 1.** Sensor data is generated randomly or entered manually. The `r` option resends the last DATA unchanged, so that every error injection is tested on the same sensor data. The sender-side calculation steps (parity, 2D parity matrix, Hamming codewords) are printed on the screen.

**Server.** For every packet a scenario is chosen from a menu (1: No Error, 2: Character Deletion, 3: Multiple Bit Flips, 4: Burst Error). The corruption is applied to the DATA field only; the scenario, the corrupted bit positions and the new DATA are printed to the terminal and written to server_log.txt.

**Client 2.** The receiver shows the recomputed values and the Hamming syndromes byte by byte, then prints the result table per method. The results are written to client2_log.txt.

**Framing.** Since TCP is a byte stream, message boundaries are marked with a `\n` character at the end of each packet; the receiver splits its buffer at `\n`. If a bit flip would produce `\n` (0x0A) inside DATA, the Server selects another corruption. SENSOR_ID is split at the first `|` and the control field at the last `|`, so the packet is still parsed correctly even if a corrupted DATA contains `|`. Transport uses Latin-1 encoding, so corrupted bytes in the 0x80–0xFF range are carried one-to-one.

**Important code sections.** Algorithms used identically on the sender and receiver side (client1.py; code comments are in Turkish):

@@code client1.py parity_bit
@@code client1.py two_d_parity
@@code client1.py hamming_check

Error injection functions (server.py):

@@code server.py character_deletion
@@code server.py multiple_bit_flips
@@code server.py burst_error

Hamming detection and correction logic on the receiver (client2.py):

@@code client2.py check_hamming

## 4. Error Injection and Error Detection Methods
### 4.1 Error Detection Algorithms
All algorithms operate on the byte sequence of DATA. The calculation steps of the sender (Client 1) and the receiver (Client 2) are printed on screen by the programs.

Worked example — DATA = `TEMP=28.5;HUM=65;AIR=42` (23 bytes = 184 bits):
- Parity: there are 83 ones; 83 mod 2 = 1, so the even-parity bit is 1.
- 2D Parity: row parities `11001110010001001011111`, column parities `00101111`; control value `2DPARITY:11001110010001001011111_00101111`.
- Hamming: one hex digit per byte; `HAMMING:83A2EA8E7FC4AE07F909EBA` (e.g. for 'T' = 01010100 the check value is 8).
- The receiver repeats the same calculation on the received DATA and compares it with the transmitted values.

#### 4.1.1 Parity Bit (even parity)
A single bit is produced so that the total number of ones in the binary representation of DATA is even: parity = (number of ones) mod 2. The receiver performs the same calculation and compares it with the transmitted bit. The method can only detect an odd number of bit changes.

#### 4.1.2 2D Parity
Each byte is one row of the matrix (8 columns). A row parity is computed for every row and a column parity for every column (bit position). The transmitted value has the form `row_parities_column_parities` (n row bits + 8 column bits). A single-bit error can be located at the intersection of the faulty row and column. When a character is deleted the number of rows changes; this length/frame mismatch is reported as a valid error detection.

#### 4.1.3 Hamming Code (12,8)
Four check bits (p1, p2, p4, p8) are computed for every byte. Codeword positions are 1–12; the check bits occupy positions 1, 2, 4 and 8, and the 8 data bits occupy positions 3, 5, 6, 7, 9, 10, 11 and 12. Each check bit covers the positions whose index has the corresponding bit set. The receiver recomputes the check bits and XORs them with the transmitted ones; the result (syndrome) gives the position of the faulty bit:
- syndrome = 0: no error,
- syndrome equals one of the data positions: single-bit error; the bit is flipped back and corrected,
- otherwise (1, 2, 4, 8 or 13–15): multi-bit error, not correctable.

The check values are transmitted as one hex digit per byte (same length as DATA); when a character is deleted the lengths no longer match and the error is detected. Detection and correction results are reported separately. To catch a wrong correction (miscorrection), Client 2 cross-checks the corrected data against the Parity and 2D Parity values; if they do not match the result is marked `CORRECTION UNRELIABLE`.

### 4.2 Error Injection Methods
All methods are applied to the DATA field only; SENSOR_ID and the control information are never modified.

| Method | Implementation |
|--------|----------------|
| Character Deletion | A character at a random index is deleted; the length decreases by one |
| Multiple Bit Flips | 2–4 bits (or a number entered by the user) at different positions of the binary representation are flipped |
| Burst Error | A contiguous block of bits (3–16 bits or user-selected) is flipped |
| No Error | The data is forwarded unmodified for verification |

The Server prints and logs every corruption to the terminal and to server_log.txt: scenario, modified bit positions, before/after binary value per byte and the new DATA.

## 5. Wireshark Analysis
The capture was made on the "Adapter for loopback traffic capture" interface and only the packets matching `tcp.port == 5000 || tcp.port == 5001` were saved to capture.pcapng (27 packets). The system has two separate TCP connections:

| Connection | Source → Destination | SYN seq (raw) | SYN-ACK seq / ack (raw) | Data packets |
|------------|----------------------|---------------|-------------------------|--------------|
| 1: Client 1 ↔ Server | 127.0.0.1:57853 → 127.0.0.1:5000 | 2002784093 | 2973225966 / 2002784094 | 4 × 116 bytes |
| 2: Server ↔ Client 2 | 127.0.0.1:57851 → 127.0.0.1:5001 | 2204824977 | 1727667160 / 2204824978 | 3 × 116 + 1 × 115 bytes |

Because the Server initiated the second connection, the "client" side of that connection in Wireshark is the Server.

### 5.1 TCP Connection and Three-Way Handshake
The SYN, SYN-ACK and ACK steps were observed on both connections. Figure 1 shows the handshake of connection 1, the data ACKs and the FIN teardown; Figure 2 shows the SYN and SYN-ACK packets of both connections with the filter `tcp.flags.syn == 1`. In relative numbers the SYN packet carries `Seq=0`, the SYN-ACK packet `Seq=0, Ack=1` and the final ACK `Seq=1, Ack=1`; because the SYN flag consumes one sequence number, the first data byte is sent with `Seq=1`. The teardown of connection 1 follows the order `[FIN, ACK]` → `[ACK]` → `[FIN, ACK]` → `[ACK]`.

![Figure 1: Client 1 ↔ Server (port 5000) connection: three-way handshake, ACK packets and FIN teardown (filter: tcp.port == 5000 && tcp.len == 0)](ekran_goruntuleri/SS-1a_handshake_client1-server_port5000.png)

![Figure 2: SYN and SYN-ACK packets of both connections (filter: tcp.flags.syn == 1 && (tcp.port == 5000 || tcp.port == 5001))](ekran_goruntuleri/SS-1b_handshake_iki_baglanti_SYN.png)

### 5.2 Data Packets and TCP Fields
The data packets carry the `[PSH, ACK]` flags and each contains a 116-byte payload (Figure 3). Figure 4 expands the TCP fields of the first data packet in the Client 1 → Server direction (Packet 7) and Figure 5 those of the first data packet in the Server → Client 2 direction (Packet 9): Source/Destination Port, Sequence Number (relative 1), Acknowledgment Number (relative 1), Header Length (20 bytes), Flags (0x018: PSH, ACK), Window, Checksum and TCP payload (116 bytes). SENSOR01, DATA and the control information (PARITY, 2DPARITY, HAMMING) are readable in clear text inside the payload.

![Figure 3: Data packets (tcp.len > 0): every packet is 116 bytes; in the Character Deletion packet Len = 115 in the Server → Client 2 direction](ekran_goruntuleri/SS-2a_veri_paketleri_listesi_Len.png)

![Figure 4: TCP header fields and payload of Packet 7 (Client 1 → Server, 57853 → 5000)](ekran_goruntuleri/SS-2b_TCP_alanlari_client1-server_paket1555.png)

![Figure 5: TCP header fields and payload of Packet 9 (Server → Client 2, 57851 → 5001)](ekran_goruntuleri/SS-2c_TCP_alanlari_server-client2_paket1557.png)

### 5.3 ACK Mechanism
The receiver returns the number of the byte following the last contiguous byte it received as the Acknowledgment Number: ACK = Seq + payload length. Examples from the capture:

| Packet | Direction | Seq | Len | Corresponding ACK |
|--------|-----------|-----|-----|-------------------|
| 7 → 8 | Client 1 → Server | 1 | 116 | Ack = 117 |
| 11 → 12 | Client 1 → Server | 117 | 116 | Ack = 233 |
| 9 → 10 | Server → Client 2 | 1 | 116 | Ack = 117 |
| 13 → 14 | Server → Client 2 | 117 | 115 | Ack = 232 (117 + 115) |

If the sender does not receive an ACK it retransmits the segment; reliable delivery is achieved with this mechanism. Because the Server forwards the packet over a new TCP connection, the seq/ack numbers of the two connections are independent of each other.

### 5.4 Evidence that the Corruption Occurs in the Payload
Figure 6 shows the Client 1 → Server stream (`tcp.stream eq 89`): DATA is identical in all four packets and the total stream is 464 bytes. Figure 7 shows the Server → Client 2 stream (`tcp.stream eq 88`); it is 463 bytes in total and DATA is corrupted as follows:
1. Clean packet.
2. `AIR=4`: Character Deletion, the trailing `2` was deleted.
3. `HUL=65;.IR=42`: Multiple Bit Flips, the character `M` became `L` and `A` became the control character 0x01.
4. `HUMB.5;AIR=42`: Burst Error, 8 consecutive bits were flipped.

In every line SENSOR01 and the `PARITY:...;2DPARITY:...;HAMMING:...` field are unchanged, and the TCP header fields (ports, flags, header length) are normal. Therefore the corruption occurred only in the application-layer data (TCP payload), not in the TCP header. In the Character Deletion packet the Len value in the Server → Client 2 direction dropped to 115 (Packet 13), whereas the same packet is 116 bytes in the Client 1 → Server direction (Packet 11).

TCP's own checksum cannot catch this corruption: the Server modifies the data at the application layer and creates a new TCP segment, so the segment checksum is recomputed for the corrupted data. Error detection therefore has to be performed at the application layer.

![Figure 6: Client 1 → Server stream (tcp.stream eq 89): DATA is the same in all packets, 464 bytes in total](ekran_goruntuleri/SS-3a_stream89_client1-server_temiz.png)

![Figure 7: Server → Client 2 stream (tcp.stream eq 88): DATA is corrupted, 463 bytes in total](ekran_goruntuleri/SS-3b_stream88_server-client2_bozuk.png)

### 5.5 Correlation of Wireshark and Application Results
| Packet (Server → Client 2) | Seen in Wireshark | Client 2 result (Figures 8 and 9) |
|----------------------------|-------------------|-----------------------------------|
| 9 | Clean DATA, Len = 116 | All three methods report DATA OK |
| 13 | `AIR=4`, Len = 115 | All three report ERROR DETECTED (length mismatch); correction not possible |
| 17 | `HUL=65;.IR=42`, Len = 116 | Parity missed it; 2D Parity and Hamming detected it; Hamming corrected it |
| 21 | `HUMB.5;AIR=42`, Len = 116 | Parity missed it; 2D Parity and Hamming detected it; correction unreliable |

At the end of the capture (Packet 27) connection 2 was closed with an `RST` because the Client 2 program was terminated; this results from the way the application was terminated and does not affect the data transfer.

## 6. Test Results
The four scenarios were tested on the same sensor data (`TEMP=28.5;HUM=65;AIR=42`) using the `r` (resend) option of Client 1. The table is the Client 2 output of the same run as the Wireshark capture (Figures 8 and 9; client2_log.txt). Because the injection positions are chosen randomly, another run may corrupt different positions.

| Scenario | Parity | 2D Parity | Hamming detection | Hamming correction |
|----------|--------|-----------|-------------------|--------------------|
| No Error | DATA OK | DATA OK | DATA OK | Not needed |
| Character Deletion (`2` deleted, 23 → 22 bytes) | ERROR DETECTED | ERROR DETECTED (23 rows sent, 22 received) | ERROR DETECTED (23 check digits, 22 bytes) | Not possible (length mismatch) |
| Multiple Bit Flips (bits 103 and 137; bytes 12 and 17) | DATA OK (missed) | ERROR DETECTED (bytes 12 and 17) | ERROR DETECTED (bytes 12 and 17) | CORRECTED (verified with Parity and 2D Parity) |
| Burst Error (bits 105–112, 8 bits; bytes 13 and 14) | DATA OK (missed) | ERROR DETECTED (all 8 columns faulty) | ERROR DETECTED (byte 14) | CORRECTION UNRELIABLE: corrected data `HUMB65`, original `HUM=65` |

![Figure 8: Client 2 results: No Error and Character Deletion](ekran_goruntuleri/SS-4a_client2_paket1-2.png)

![Figure 9: Client 2 results: Multiple Bit Flips and Burst Error](ekran_goruntuleri/SS-4b_client2_paket3-4.png)

The Burst Error row is noteworthy: because the 8-bit block spans two bytes, Hamming saw a single-bit error in byte 14 and corrected the wrong bit (`HUMB65`). Client 2 cross-checked the corrected data against Parity and 2D Parity and marked it as UNRELIABLE. Parity missed the error because an even number (8) of bits changed. In addition, the 7-bit corruption in byte 13 was not seen by the Hamming syndrome: XOR-ing the positions of the corrupted data bits (5, 6, 7, 9, 10, 11, 12) gives 0; the error only appears in the row parity of 2D Parity (byte 13).

### 6.1 Missed Errors (False Negatives) and Their Technical Reasons
The following cases were verified in code on DATA = `TEMP=28.5;HUM=65;AIR=42`.

| Algorithm | Missed error | Technical reason |
|-----------|--------------|------------------|
| Parity Bit | Flipping an even number of bits; an even-length burst; deleting a character with an even number of ones (e.g. M = 0x4D, four ones) | The single bit only encodes whether the number of ones in the whole data is odd or even; an even number of changes does not alter this parity |
| 2D Parity | Changing the four corner bits of a rectangle (the same two columns in two bytes) | An even number of changes occurs in every affected row and column, so all row and column parities are preserved. The same error is also missed by the Parity Bit; Hamming catches it |
| Hamming (12,8) | Flipping the top three bits of one byte (data positions 3, 5, 6); bit sets within a byte whose positions XOR to 0 | Since 3 ⊕ 5 ⊕ 6 = 0 the syndrome is 0. In addition, a two-bit error in the same byte can make the syndrome point to a wrong data position and cause a wrong correction |

### 6.2 Character Deletion
When a character is deleted the bit/byte length changes, so matrix-based (2D Parity) and block-based (Hamming) algorithms report a frame mismatch; this is a valid detection. Correction is impossible because the position and value of the deleted character cannot be known.

### 6.3 Comparison
| Property | Parity | 2D Parity | Hamming (12,8) |
|----------|--------|-----------|----------------|
| Overhead | 1 bit | n + 8 bits | 4 bits / byte (50%) |
| Single-bit error | Detected | Detected and located | Detected and corrected |
| Double bit / burst | Usually missed | Mostly detected | Mostly detected; no correction guarantee |
| Character deletion | Depends on parity | Detected by length | Detected by length |

## 7. Conclusion and Evaluation
All three methods produced the correct result for error-free transmission (DATA OK) and detected corruptions with different capabilities. The Parity Bit has the lowest overhead but misses an even number of bit changes and even-length bursts. 2D Parity catches corruptions over a much wider range and can locate a single-bit error; it can still miss double errors arranged in a rectangular pattern. Hamming Code has the highest overhead; it can correct single-bit errors, but offers no correction guarantee for multi-bit errors and character deletion, and some patterns (e.g. the top three bits) make the syndrome 0 and go unnoticed. It was observed that Hamming correction alone is not reliable, so the corrected data should be verified with an additional check.

The Wireshark analysis showed that the corruption takes place in the application-layer data (TCP payload), not in the TCP header. TCP's reliable delivery (sequence numbers, ACKs) and its checksum do not notice such application-layer corruption; therefore error detection must additionally be performed at the application layer.

## Appendices
- Appendix A: client1.py, server.py, client2.py
- Appendix B: capture.pcapng (Wireshark capture)
- Appendix C: server_log.txt, client2_log.txt, sonuc_tablolari.txt
- Source code repository: https://github.com/parzival6564-ai/datacom
