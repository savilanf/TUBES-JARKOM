import socket
import threading
import time

# TIPS PAS DEMO: Ubah TARGET_WEB_SERVER_IP ke IP laptop Chila (Web Server) di Lab!
TARGET_WEB_SERVER_IP = "127.0.0.1"       # IP laptop Chila (Web Server)
TARGET_WEB_SERVER_PORT = 8000            # Port TCP Web Server
TARGET_UDP_SERVER_PORT = 9000            # Port UDP Web Server (Sesuai modul wajib 9000)

PROXY_IP = "0.0.0.0"                     # Menerima koneksi dari luar (Laptop Arrum)
PROXY_TCP_PORT = 8080                    # Port TCP Proxy Server
PROXY_UDP_PORT = 9000                    # UDP Proxy mendengarkan di port 9000
BUFFER_SIZE = 4096

CACHE = {}
CACHE_LOCK = threading.Lock()

def log_proxy(client_ip, url, status, process_time):
    """Format Log Standar Langkah 3 & 4: IP Client, URL, Status Cache, Waktu Respons"""
    print(f"[PROXY LOG] Client IP: {client_ip} | URL: {url} | Cache: {status} | Waktu Respons: {process_time*1000:.2f} ms")

def handle_tcp_client(client_socket, client_addr):
    start_time = time.time()
    server_socket = None
    url = "UNKNOWN"
    
    try:
        client_socket.settimeout(5)
        request = client_socket.recv(BUFFER_SIZE)
        if not request:
            return
            
        try:
            first_line = request.decode('utf-8', errors='ignore').split('\r\n')[0]
            url = first_line.split()[1]
        except:
            pass
            
        # 1. MEKANISME CACHE HIT (Langkah 4)
        with CACHE_LOCK:
            if url in CACHE:
                process_time = time.time() - start_time
                log_proxy(client_addr[0], url, "HIT", process_time)
                client_socket.sendall(CACHE[url])
                return
                
        # 2. MEKANISME CACHE MISS / FORWARDING (Langkah 2 & 3)
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.settimeout(5)
        
        try:
            server_socket.connect((TARGET_WEB_SERVER_IP, TARGET_WEB_SERVER_PORT))
            server_socket.sendall(request)
            
            response = b""
            while True:
                chunk = server_socket.recv(BUFFER_SIZE)
                if not chunk:
                    break
                response += chunk
                
            if response:
                # Disimpan ke memori lokal proxy dengan aman tanpa race condition (Langkah 6)
                with CACHE_LOCK:
                    CACHE[url] = response
                    
                client_socket.sendall(response)
                process_time = time.time() - start_time
                log_proxy(client_addr[0], url, "MISS", process_time)
                
        # 3. MEKANISME PENANGANAN / PROPAGASI GALAT (Langkah 5)
        except socket.timeout:
            error_msg = b"HTTP/1.1 504 Gateway Timeout\r\nContent-Type: text/html\r\nContent-Length: 29\r\n\r\n<h1>504 Gateway Timeout</h1>"
            client_socket.sendall(error_msg)
            process_time = time.time() - start_time
            log_proxy(client_addr[0], url, "504 Gateway Timeout", process_time)
            
        except Exception:
            error_msg = b"HTTP/1.1 502 Bad Gateway\r\nContent-Type: text/html\r\nContent-Length: 25\r\n\r\n<h1>502 Bad Gateway</h1>"
            client_socket.sendall(error_msg)
            process_time = time.time() - start_time
            log_proxy(client_addr[0], url, "502 Bad Gateway", process_time)
            
    except Exception as e:
        print(f"[-] Error internal proxy: {e}")
    finally:
        client_socket.close()
        if server_socket: server_socket.close()

def start_tcp_proxy():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((PROXY_IP, PROXY_TCP_PORT))
    server.listen(15)
    
    while True:
        try:
            client, addr = server.accept()
            t = threading.Thread(target=handle_tcp_client, args=(client, addr))
            t.daemon = True
            t.start()
        except Exception:
            break

def handle_udp_packet(data, client_addr, proxy_udp_socket):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.settimeout(2)
    try:
        # Lempar paket dari Client Arrum ke Web Server Chila
        server_socket.sendto(data, (TARGET_WEB_SERVER_IP, TARGET_UDP_SERVER_PORT))
        # Terima jawaban echo dari Web Server Chila
        response, _ = server_socket.recvfrom(BUFFER_SIZE)
        # Kembalikan jawaban ke Client Arrum
        proxy_udp_socket.sendto(response, client_addr)
    except socket.timeout:
        pass
    finally:
        server_socket.close()

def start_udp_proxy():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind((PROXY_IP, PROXY_UDP_PORT))
    
    while True:
        try:
            data, addr = server.recvfrom(BUFFER_SIZE)
            t = threading.Thread(target=handle_udp_packet, args=(data, addr, server))
            t.daemon = True
            t.start()
        except Exception:
            break

if __name__ == '__main__':
    # LOG PERTAMA: Wajib memprint kalimat saklek pesanan lembar modul Langkah 1
    print("\n" + "="*65)
    print(f"Proxy listening on port {PROXY_TCP_PORT}")
    print("="*65 + "\n")
    
    t_tcp = threading.Thread(target=start_tcp_proxy, name="Proxy-TCP-Main")
    t_udp = threading.Thread(target=start_udp_proxy, name="Proxy-UDP-Main")
    
    t_tcp.start()
    t_udp.start()
    
    t_tcp.join()
    t_udp.join()