import socket
import threading
import time

# CONFIGURASI PROXY
TARGET_WEB_SERVER_IP = "127.0.0.1"       # IP laptop Chila (Web Server)
TARGET_WEB_SERVER_PORT = 8000            # Port TCP Web Server [cite: 31]
TARGET_UDP_SERVER_PORT = 9000            # Port UDP Web Server [cite: 31]

PROXY_IP = "0.0.0.0"                     # TETAPKAN "0.0.0.0" agar Proxy mau menerima koneksi dari laptop client Arrum
PROXY_TCP_PORT = 8080                    # Port TCP Proxy Server [cite: 26]
PROXY_UDP_PORT = 9050                    # Port UDP Proxy Server [cite: 31]
# ntar kalo coba bareng" ganti 9000 

BUFFER_SIZE = 4096

CACHE = {}
CACHE_LOCK = threading.Lock()

def log_proxy(protocol, client_addr, target_ip, status, size, duration):
    print(f"[PROXY] [{protocol}] Client: {client_addr} -> TARGET: {target_ip} | Status: {status} | Size: {size}B | Time: {duration:.4f}s")

# HANDLER TCP
def handle_tcp_client(client_socket, client_addr):
    start_time = time.time()
    server_socket = None
    
    try:
        client_socket.settimeout(5)
        
        request = client_socket.recv(BUFFER_SIZE)
        if not request:
            return
            
        try:
            first_line = request.decode('utf-8', errors='ignore').split('\r\n')[0]
            url = first_line.split()[1]
        except:
            url = "UNKNOWN"
            
        with CACHE_LOCK:
            if url in CACHE:
                log_proxy("TCP", client_addr, TARGET_WEB_SERVER_IP, "CACHE HIT", len(CACHE[url]), time.time() - start_time)
                client_socket.sendall(CACHE[url])
                return
                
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
                with CACHE_LOCK:
                    CACHE[url] = response
                    
                client_socket.sendall(response)
                log_proxy("TCP", client_addr, TARGET_WEB_SERVER_IP, "CACHE MISS / FORWARD", len(response), time.time() - start_time)
                
        except socket.timeout:
            error_msg = b"HTTP/1.1 504 Gateway Timeout\r\n\r\n"
            client_socket.sendall(error_msg)
            log_proxy("TCP", client_addr, TARGET_WEB_SERVER_IP, "504 TIMEOUT", 0, time.time() - start_time)
        except Exception as e:
            error_msg = b"HTTP/1.1 502 Bad Gateway\r\n\r\n"
            client_socket.sendall(error_msg)
            log_proxy("TCP", client_addr, TARGET_WEB_SERVER_IP, f"502 ERROR ({e})", 0, time.time() - start_time)
            
    except Exception as e:
        print(f"[-] Error Proxy TCP: {e}")
    finally:
        if client_socket: client_socket.close()
        if server_socket: server_socket.close()

def start_tcp_proxy():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((PROXY_IP, PROXY_TCP_PORT))
    server.listen(10)
    print(f"[*] Proxy TCP berjalan di {PROXY_IP}:{PROXY_TCP_PORT}")
    
    while True:
        client, addr = server.accept()
        t = threading.Thread(target=handle_tcp_client, args=(client, addr))
        t.daemon = True
        t.start()

# HANDLER UDP
def handle_udp_packet(data, client_addr, proxy_udp_socket):
    start_time = time.time()
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.settimeout(2)
    
    try:
        server_socket.sendto(data, (TARGET_WEB_SERVER_IP, TARGET_UDP_SERVER_PORT))
        
        response, _ = server_socket.recvfrom(BUFFER_SIZE)
        
        proxy_udp_socket.sendto(response, client_addr)
        
        log_proxy("UDP", client_addr, TARGET_WEB_SERVER_IP, "FORWARDED", len(data), time.time() - start_time)
        
    except socket.timeout:
        log_proxy("UDP", client_addr, TARGET_WEB_SERVER_IP, "DROP (TIMEOUT)", len(data), time.time() - start_time)
    except Exception as e:
        print(f"[-] Error UDP Forward: {e}")
    finally:
        server_socket.close()

def start_udp_proxy():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind((PROXY_IP, PROXY_UDP_PORT))
    print(f"[*] Proxy UDP berjalan di {PROXY_IP}:{PROXY_UDP_PORT}")
    
    while True:
        try:
            data, addr = server.recvfrom(BUFFER_SIZE)
            t = threading.Thread(target=handle_udp_packet, args=(data, addr, server))
            t.daemon = True
            t.start()
        except Exception as e:
            print(f"[-] Error Main UDP Proxy: {e}")

if __name__ == '__main__':
    t_tcp = threading.Thread(target=start_tcp_proxy)
    t_udp = threading.Thread(target=start_udp_proxy)
    
    t_tcp.start()
    t_udp.start()
    
    t_tcp.join()
    t_udp.join()