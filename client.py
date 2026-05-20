import sys
import socket
import time
import threading

# CONFIGURASI CLIENT
TARGET_IP   = "192.168.100.228"      # IP laptop Dilla (Proxy Server)
TCP_PORT    = 8080             # Port TCP Proxy
UDP_PORT    = 9050             # Port UDP Echo Server
# ntar kalo coba bareng" ganti 9000

BUFFER_SIZE = 4096             # Buffer size untuk menerima data

def tcp_request(file_path="/index.html", label="Client"):
    try:
        start = time.perf_counter()
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(4)
        s.connect((TARGET_IP, TCP_PORT))
        
        # Kirim Request HTTP Resmi
        req = f"GET {file_path} HTTP/1.1\r\nHost: {TARGET_IP}\r\nConnection: close\r\n\r\n"
        s.sendall(req.encode())
        
        # Ambil Respons Balikan menggunakan BUFFER_SIZE
        res = b""
        while True:
            chunk = s.recv(BUFFER_SIZE)
            if not chunk: break
            res += chunk
        s.close()
        
        res_text = res.decode("utf-8", errors="ignore")
        
        # Memisahkan baris status, header, dan konten (body)
        lines = res_text.split("\r\n")
        status_line = lines[0] if lines else "HTTP/1.1 500 Internal Error"
        body = res_text.split("\r\n\r\n", 1)[1] if "\r\n\r\n" in res_text else ""
        
        print(f"\n[{label}] Request Path : {file_path}")
        print(f"[{label}] Status Line  : {status_line}")
        print(f"[{label}] Waktu Respons : {(time.perf_counter()-start)*1000:.2f} ms")
        print("-" * 50)
        print(body.strip() if body else "(Konten Kosong / Log Terkirim)")
        print("-" * 50)
        
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        print(f"\n[-] [{label}] Gagal terhubung ke Proxy: {e}")
        print(f"[{label}] Status Line  : HTTP/1.1 502 Bad Gateway (Server Chila Mati)")
        print("-" * 50)

def run_concurrent_test():
    print("\n" + "="*15 + " MULAI PENGUJIAN BEBAN KONKUREN " + "="*15)
    # TAHAP 1: Uji Cache MISS (Kirim 5 file berbeda barengan)
    print("\n[TAHAP 1] Menembak file BERBEDA bersamaan (Memicu MISS)...")
    files = ["/page1.html", "/page2.html", "/page3.html", "/page4.html", "/page5.html"]
    threads = [threading.Thread(target=tcp_request, args=(files[i], f"Client-MISS-{i+1}")) for i in range(5)]
    for t in threads: t.start()
    for t in threads: t.join()
    
    time.sleep(1.5)
    
    # TAHAP 2: Uji Cache HIT (Kirim 5 file sama barengan)
    print("\n[TAHAP 2] Menembak file SAMA bersamaan (Memicu HIT)...")
    threads = [threading.Thread(target=tcp_request, args=("/page1.html", f"Client-HIT-{i+1}")) for i in range(5)]
    for t in threads: t.start()
    for t in threads: t.join()
    print("=" * 62 + "\n")

def udp_qos_ping(total_packet=20):
    print(f"\n=== MODE UDP: QOS PINGER ke {TARGET_IP}:{UDP_PORT} ===")
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(1)
    rtts, lost = [], 0
    start_test = time.perf_counter()

    for seq in range(1, total_packet + 1):
        try:
            send_time = time.perf_counter()
            s.sendto(f"Ping {seq} {time.time()}".encode(), (TARGET_IP, UDP_PORT))
            data, addr = s.recvfrom(BUFFER_SIZE)
            rtts.append((time.perf_counter() - send_time) * 1000)
            print(f"Reply from {addr[0]} seq={seq} RTT={rtts[-1]:.2f} ms")
        except socket.timeout:
            lost += 1
            print(f"Request timed out: seq={seq}")
        time.sleep(0.1)
        
    duration = time.perf_counter() - start_test
    s.close()
    
    print("\n=== STATISTIK QOS UDP ===")
    print(f"Packet Loss : {(lost/total_packet)*100:.2f}% ({lost}/{total_packet})")
    if rtts:
        diffs = [abs(rtts[i] - rtts[i-1]) for i in range(1, len(rtts))]
        jitter = sum(diffs)/len(diffs) if diffs else 0
        print(f"RTT Min/Avg/Max : {min(rtts):.2f} / {sum(rtts)/len(rtts):.2f} / {max(rtts):.2f} ms")
        print(f"Jitter          : {jitter:.2f} ms")
        print(f"Throughput      : {((len(rtts)*128*8)/duration)/1000:.2f} kbps")

if __name__ == "__main__":
    mode = f"{sys.argv[1].lower()} {sys.argv[2].lower()}" if len(sys.argv) > 2 else "menu"
    
    if "tcp" in mode:
        path = sys.argv[3] if len(sys.argv) > 3 else "/index.html"
        tcp_request(path)
    elif "udp" in mode:
        udp_qos_ping(20)
    elif "concurrent" in mode:
        run_concurrent_test()
    else:
        print("\n[!] Format perintah salah!")
        print("-" * 65)
        print("   KONDISI UTAMA JARINGAN:")
        print("   - Pastikan Chila sudah menjalankan: python webserver.py")
        print("   - Pastikan Dilla sudah menjalankan: python proxy.py")
        print("-" * 65)
        print("   MODUL PENGUJIAN CLIENT (DI TERMINAL ARRUM):")
        print("   1. Berkas Valid (Cache MISS) : python client.py -mode tcp")
        print("   2. Berkas Valid (Cache HIT)  : python client.py -mode tcp")
        print("   3. Berkas Hilang (Error 404) : python client.py -mode tcp /missing.html")
        print("   4. Propagasi Galat (Error 502): python client.py -mode tcp /test-error.html")
        print("   5. Parameter Jaringan UDP (QoS)  : python client.py -mode udp")
        print("   6. Beban Konkuren Banyak     : python client.py -mode concurrent")
        print("-" * 65)
        print("   VERIFIKASI VISUAL BROWSER CHROME ARRUM:")
        print("   Buka URL -> http://192.168.100.228:8080/index.html")
        print("-" * 65)