import socket
import threading
import os
import time
from datetime import datetime

SERVER_IP = "0.0.0.0"  # Menerima koneksi dari luar (Proxy Dilla)
TCP_PORT = 8000        # Port TCP utama untuk HTTP
UDP_PORT = 9000        # Port UDP untuk QoS Echo
WWW_DIR = "./www"      # Nama folder tempat menyimpan index.html
BUFFER_SIZE = 4096

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_activity(protocol, client_ip, action, status, size, process_time):
    """Mencatat aktivitas standar server ke terminal"""
    print(f"[{get_timestamp()}] [{protocol}] Client: {client_ip} | {action} | {status} | Size: {size}B | Time: {process_time:.4f}s")

def handle_tcp_client(client_socket, client_address):
    start_time = time.time()
    # Menampilkan log pembuatan thread baru secara spesifik untuk mematuhi poin Langkah 5 di modul
    thread_name = threading.current_thread().name
    print(f"[{get_timestamp()}] [THREAD] Membuat thread baru ({thread_name}) untuk menangani koneksi dari {client_address[0]}")
    
    try:
        client_socket.settimeout(10)
        request = client_socket.recv(BUFFER_SIZE).decode('utf-8', errors='ignore')
        
        if not request or not request.strip():
            return
            
        lines = request.split('\n')
        request_line = lines[0].strip().split()
        
        if len(request_line) < 2:
            return
            
        method = request_line[0]
        path = request_line[1]
        
        if path == '/' or not path:
            path = '/index.html'
            
        filename = path.lstrip('/')
        filepath = os.path.join(WWW_DIR, filename)
        
        response_header = ""
        response_body = b""
        status_code = ""
        
        if os.path.exists(filepath) and os.path.isfile(filepath):
            with open(filepath, 'rb') as f:
                response_body = f.read()
                
            status_code = "200 OK"
            response_header = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: text/html\r\n"
                f"Content-Length: {len(response_body)}\r\n"
                f"Connection: close\r\n\r\n"
            )
        else:
            status_code = "404 Not Found"
            response_body = b"<h1>404 File Not Found</h1>"
            response_header = (
                f"HTTP/1.1 404 Not Found\r\n"
                f"Content-Type: text/html\r\n"
                f"Content-Length: {len(response_body)}\r\n"
                f"Connection: close\r\n\r\n"
            )
            
        client_socket.sendall(response_header.encode('utf-8') + response_body)
        
        process_time = time.time() - start_time
        log_activity("TCP", client_address[0], f"{method} {path}", status_code, len(response_body), process_time)
        
    except socket.timeout:
        print(f"[-] [{get_timestamp()}] Koneksi timeout dari {client_address[0]}")
    except Exception as e:
        print(f"[-] [{get_timestamp()}] Error handling TCP client: {e}")
    finally:
        client_socket.close()

def start_tcp_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server.bind((SERVER_IP, TCP_PORT))
        server.listen(15)  # Ditambahkan kapasitas antrean tampung beban konkuren
        
        while True:
            client_sock, client_addr = server.accept()
            # Thread dinamai secara otomatis menggunakan counter increment (Worker-X)
            worker = threading.Thread(target=handle_tcp_client, args=(client_sock, client_addr))
            worker.daemon = True
            worker.start()
            
    except Exception as e:
        print(f"[-] Gagal menjalankan TCP Server: {e}")
    finally:
        server.close()

def start_udp_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        server.bind((SERVER_IP, UDP_PORT))
        
        while True:
            data, addr = server.recvfrom(BUFFER_SIZE)
            start_time = time.time()
            
            # Memantulkan kembali payload yang identik (echo) sesuai syarat Langkah 4
            server.sendto(data, addr)
            
            process_time = time.time() - start_time
            action_msg = data.decode('utf-8', errors='ignore').split()
            action_label = f"ECHO ({action_msg[0]} {action_msg[1]})" if len(action_msg) >= 2 else "ECHO"
            
            log_activity("UDP", addr[0], action_label, "200 OK", len(data), process_time)
            
    except Exception as e:
        print(f"[-] Gagal menjalankan UDP Server: {e}")
    finally:
        server.close()

if __name__ == '__main__':
    if not os.path.exists(WWW_DIR):
        os.makedirs(WWW_DIR)
        
    # LOG PERTAMA: Wajib memprint kalimat saklek pesanan lembar modul Langkah 1
    print("\n" + "="*60)
    print(f"Server running on port {TCP_PORT}/{UDP_PORT}")
    print("="*60 + "\n")
        
    tcp_thread = threading.Thread(target=start_tcp_server, name="TCP-Main")
    udp_thread = threading.Thread(target=start_udp_server, name="UDP-Main")
    
    tcp_thread.start()
    udp_thread.start()
    
    tcp_thread.join()
    udp_thread.join()