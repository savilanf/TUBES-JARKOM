import sys
import socket
import time
import threading
import math

# TIPS PAS DEMO: Ubah TARGET_IP ke IP laptop Proxy Dilla di Lab!
TARGET_IP   = "127.0.0.1"           # IP laptop Dilla (Proxy Server)
TCP_PORT    = 8080                  # Port TCP Proxy (Sesuai Langkah 4 Browser)
UDP_PORT    = 9000                  # Port UDP Proxy
BUFFER_SIZE = 4096                  # Buffer size bawaan tugas kelompok

def tcp_request(file_path="/index.html", label="Client"):
    """Fungsi Request TCP untuk Langkah 1: Menampilkan full response HTML di terminal"""
    try:
        start = time.perf_counter()
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(4)
        s.connect((TARGET_IP, TCP_PORT))
        
        req = f"GET {file_path} HTTP/1.1\r\nHost: {TARGET_IP}\r\nConnection: close\r\n\r\n"
        s.sendall(req.encode())
        
        res = b""
        while True:
            chunk = s.recv(BUFFER_SIZE)
            if not chunk: break
            res += chunk
        s.close()
        
        res_text = res.decode("utf-8", errors="ignore")
        lines = res_text.split("\r\n")
        status_line = lines[0] if lines else "HTTP/1.1 500 Internal Error"
        body = res_text.split("\r\n\r\n", 1)[1] if "\r\n\r\n" in res_text else ""
        
        print(f"\n[{label}] Request Path : {file_path}")
        print(f"[{label}] Status Line  : {status_line}")
        print(f"[{label}] Waktu Respons : {(time.perf_counter()-start)*1000:.2f} ms")
        print("-" * 50)
        # LOSSS UTUH! Menampilkan isi file HTML sesuai instruksi Langkah 1 Modul
        print(body.strip() if body else "(Konten Kosong / Log Terkirim)")
        print("-" * 50)
        
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        print(f"\n[-] [{label}] Gagal terhubung ke Proxy: {e}")
        print(f"[{label}] Status Line  : HTTP/1.1 502 Bad Gateway (Server Chila Mati)")
        print("-" * 50)

def tcp_concurrent_request(file_path, client_label):
    """Fungsi Khusus Langkah 5: Simulasi Multi-Client (Output Ringkas 1 Baris)"""
    try:
        start = time.perf_counter()
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(4)
        s.connect((TARGET_IP, TCP_PORT))
        
        req = f"GET {file_path} HTTP/1.1\r\nHost: {TARGET_IP}\r\nConnection: close\r\n\r\n"
        s.sendall(req.encode())
        
        res = b""
        while True:
            chunk = s.recv(BUFFER_SIZE)
            if not chunk: break
            res += chunk
        s.close()
        
        duration = time.perf_counter() - start
        bytes_received = len(res)
        
        print(f"{client_label}: Sukses ({bytes_received} bytes, {duration:.2f}s)")
        
    except Exception:
        print(f"{client_label}: Gagal (Server Mati/RTO)")

def run_concurrent_test():
    """Langkah 5: Mengaktifkan Pengujian Multi-Client 5 Paralel Tanpa Blocking/Crash"""
    print("\n[Multi-Client] Menjalankan 5 client paralel...")
    
    threads = []
    for i in range(1, 6):
        t = threading.Thread(target=tcp_concurrent_request, args=("/index.html", f"Client-{i}"))
        threads.append(t)
        
    for t in threads: t.start()
    for t in threads: t.join()
    
    print("[Multi-Client] Selesai.")

def udp_qos_ping(total_packet=10):
    """Langkah 2: Mode UDP QoS Pinger dengan parameter RTT per paket dan statistik akhir"""
    print(f"\n=== MODE UDP: QOS PINGER ke {TARGET_IP}:{UDP_PORT} ===")
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(1)  # Ketentuan modul: Timeout 1 detik per paket
    
    rtts = []
    lost = 0
    total_payload_bytes = 0
    start_test = time.perf_counter()

    for seq in range(1, total_packet + 1):
        try:
            payload = f"Ping {seq} {time.time()}"
            payload_bytes = payload.encode()
            
            send_time = time.perf_counter()
            s.sendto(payload_bytes, (TARGET_IP, UDP_PORT))
            
            data, addr = s.recvfrom(BUFFER_SIZE)
            rtts.append((time.perf_counter() - send_time) * 1000)
            
            total_payload_bytes += len(data)
            # Memenuhi ketentuan keluaran per paket: RTT (ms) atau "Request timed out"
            print(f"Reply from {addr[0]} seq={seq} RTT={rtts[-1]:.2f} ms")
        except socket.timeout:
            lost += 1
            print(f"Request timed out: seq={seq}")
        time.sleep(0.1)
        
    duration = time.perf_counter() - start_test
    s.close()
    
    print("\n=== STATISTIK AKHIR QoS UDP ===")
    packet_loss_pct = (lost / total_packet) * 100
    print(f"Packet Loss : {packet_loss_pct:.2f}% ({lost}/{total_packet})")
    
    if rtts:
        print(f"RTT Min/Avg/Max : {min(rtts):.2f} / {sum(rtts)/len(rtts):.2f} / {max(rtts):.2f} ms")
        
        # Rumus Jitter Standar Deviasi
        diffs = [rtts[i] - rtts[i-1] for i in range(1, len(rtts))]
        if len(diffs) > 1:
            avg_diff = sum(diffs) / len(diffs)
            variance = sum((x - avg_diff) ** 2 for x in diffs) / (len(diffs) - 1)
            jitter = math.sqrt(variance)
        else:
            jitter = 0.0
        print(f"Jitter          : {jitter:.2f} ms")
        
        # Rumus Throughput (kbps)
        total_bits = total_payload_bytes * 8
        throughput_kbps = (total_bits / duration) / 1000 if duration > 0 else 0
        print(f"Throughput      : {throughput_kbps:.2f} kbps")

if __name__ == "__main__":
    args_string = " ".join(sys.argv[1:]).lower()
    
    if "tcp" in args_string:
        path = sys.argv[3] if len(sys.argv) > 3 else "/index.html"
        tcp_request(path)
    elif "udp" in args_string:
        udp_qos_ping(10)  # Wajib minimal 10 paket sesuai regulasi Langkah 2 Modul
    elif "concurrent" in args_string:
        run_concurrent_test()
    else:
        print("\n[!] Perintah Kurang Lengkap / Salah!")
        print("-" * 65)
        print("   PERINTAH TERMINAL ARRUM SESUAI MODUL:")
        print("   * Uji Cache MISS       : python client.py -mode tcp")
        print("   * Uji Cache HIT        : python client.py -mode tcp")
        print("   * Uji Error 404        : python client.py -mode tcp /missing.html")
        print("   * Uji Error 502        : python client.py -mode tcp /test-error.html")
        print("   * Uji Parameter QoS    : python client.py -mode udp")
        print("   * Uji Beban Konkuren   : python client.py -mode concurrent")
        print("-" * 65)