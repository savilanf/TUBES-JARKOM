# 📘 Panduan Skenario Demo Tugas Besar Jaringan Komputer
**Topologi Kelompok:** Web Server (Chila) ↔️ Proxy Server (Dilla) ↔️ Client (Arrum)

---

## 🛠️ FASE 1: PERSIAPAN UTAMA (Sebelum Memanggil Aslab)

1. **Koneksi Jaringan:** * Hubungkan laptop **Chila**, **Dilla**, dan **Arrum** ke satu jaringan Wi-Fi atau Hotspot yang sama.
2. **Sinkronisasi Waktu (Jam):**
   * Buka pengaturan waktu Windows di masing-masing laptop, lalu klik tombol **"Sync Now"** secara bersamaan agar pembacaan log waktu akurat.
3. **Matikan Firewall:**
   * Laptop Chila dan Dilla wajib mematikan sementara *Windows Defender Firewall* agar paket data tidak diblokir secara sepihak oleh OS.
4. **Struktur Folder Web Server (Chila):**
   * Pastikan file halaman web utama (`index.html`) berada di dalam folder bernama `www`. 
   * Folder `www` ini posisinya harus diletakkan bersebelahan (satu direktori) dengan file `webserver.py`.
5. **Konfigurasi IP Target (Arrum):**
   * Pastikan baris menu petunjuk paling bawah di `client.py` sudah diubah menggunakan IP asli laptop Dilla (Proxy), contoh: `http://192.168.100.228:8080/index.html` (Bukan `127.0.0.1` lagi).

---

## ⏰ FASE 2: ALUR MENYALAKAN SISTEM (Saat Aslab Datang)

Jalankan seluruh sistem dengan urutan run mundur (Mulai dari Wireshark ➡️ Server Utama ➡️ Proxy ➡️ Client):

### 1. Laptop Dilla (Proxy Server) — AKTIFKAN WIRESHARK FIRST!
* **Langkah A (Wireshark):**
  1. Buka aplikasi **Wireshark**.
  2. Pilih *interface* jaringan yang sedang aktif (pilih **Wi-Fi**).
  3. Masukkan *Display Filter* sakti pada kolom hijau di bagian atas:
     ```text
     tcp.port == 8080 || tcp.port == 8000 || udp.port == 9000
     ```
  4. Klik **Tombol Sirip Hiu Biru (Start Capture)** di pojok kiri atas. Biarkan Wireshark merekam kosong terlebih dahulu di latar belakang.
* **Langkah B (Proxy Python):**
  1. Buka CMD/Terminal baru.
  2. Jalankan program proxy: `python proxy.py` tapi tunggu Chila jalanin Web Server
  3. Pastikan muncul log: `Proxy listening on port 8080`.

### 2. Laptop Chila (Web Server)
* Buka CMD/Terminal, lalu jalankan server utama: `python webserver.py`
* Pastikan muncul log: `Server running on port 8000/9000, thread pool siap`.

### 3. Laptop Arrum (Client)
* Buka CMD/Terminal, masuk ke direktori tempat menyimpan file `client.py`.
* Siap mengeksekusi menu pengujian.

---

## 🎯 FASE 3: BABAK EKSEKUSI DEMO MODUL (Terminal Arrum)

Arrum bertindak sebagai eksekutor utama di terminal CMD dengan mengetikkan perintah memanjang ke bawah secara berurutan:

### 📑 Langkah 1: Berkas Valid (HTTP 200 OK) & Pembuktian Mekanisme Caching
* **Tembakan Pertama (Memicu CACHE MISS):**
  * Arrum ketik di terminal: `python client.py -mode tcp` lalu Enter.
  * *Hasil Pengamatan:* Terminal Arrum menampilkan potongan konten HTML. Terminal Dilla mencetak log bertuliskan **`CACHE MISS`**. Terminal Chila mencatat ada request masuk dari Dilla.
* **Tembakan Kedua (Memicu CACHE CACHE HIT):**
  * Arrum ketik perintah yang sama LAGI: `python client.py -mode tcp` lalu Enter.
  * *Hasil Pengamatan:* Konten HTML keluar secara instan di terminal Arrum. Terminal Dilla mencetak log bertuliskan **`CACHE HIT`**. Terminal Chila bersih/kosong dari log baru (Membuktikan proxy sukses menyajikan file langsung dari memory tanpa mengganggu server).

### 📑 Langkah 2: Berkas Tidak Ditemukan (HTTP 404 Not Found)
* Arrum ketik di terminal: `python client.py -mode tcp /missing.html` lalu Enter.
* *Hasil Pengamatan:* Terminal Arrum akan membaca respons eror resmi dan mencetak teks: `[Client] Status Line  : HTTP/1.1 404 Not Found`.

### 📑 Langkah 3: Pengujian Parameter Kualitas Jaringan (UDP QoS Pinger)
* Arrum ketik di terminal: `python client.py -mode udp` lalu Enter.
* *Hasil Pengamatan:* Paket data UDP Echo mengalir sebanyak 20 paket secara cepat, lalu terminal Arrum otomatis mencetak tabel rangkuman parameter jaringan yang mencakup **Packet Loss (%), RTT Min/Avg/Max, Jitter, dan Throughput (kbps)**.

### 📑 Langkah 4: Pengujian Beban Konkuren Banyak Client (Multithreading)
* Arrum ketik di terminal: `python client.py -mode concurrent` lalu Enter.
* *Hasil Pengamatan:* Skrip internal akan otomatis membuat thread terpisah dan menembak proxy secara serentak. Terminal Dilla dan Chila akan langsung dipenuhi log pembuatan *thread* baru secara bersamaan untuk melayani lonjakan request tanpa adanya gejala *crash* ataupun *blocking*.

### 📑 Langkah 5: Pembuktian Propagasi Galat (HTTP 502 Bad Gateway)
* **Aksi di Laptop Chila:** Chila mematikan Web Server utama secara paksa (Tekan `Ctrl + C` atau langsung silang merah jendela CMD Chila). Laptop Proxy Dilla biarkan tetap hidup normal.
* **Aksi di Laptop Arrum:** Arrum ketik perintah file baru di terminal: `python client.py -mode tcp /test-error.html` lalu Enter.
* *Hasil Pengamatan:* Jalur ke server utama terputus, proxy Dilla mendeteksi gangguan tersebut dan melemparkannya ke client. Terminal Arrum akan menangkap pengecualian (*exception*) tersebut dan mencetak teks: `[Client] Status Line  : HTTP/1.1 502 Bad Gateway (Server Chila Mati)`.

---

## 🏁 FASE 4: EVALUASI AKHIR & PEMBUKTIAN VISUAL WIRESHARK

1. **Nyalakan Ulang Server:** Chila jalankan kembali server utamanya (`python webserver.py`).
2. **Verifikasi Visual Web:** Arrum membuka browser Google Chrome di laptopnya, lalu mengetikkan URL IP milik Dilla di kolom pencarian: `http://192.168.100.228:8080/index.html`. Halaman web kelompok kalian akan tampil secara visual dengan utuh dan cantik.
3. **Kunci Rekaman Wireshark:** Dilla kembali ke aplikasi Wireshark, lalu klik **Tombol Kotak Merah (Stop Capture)** di pojok kiri atas untuk mengunci data.
4. **Tunjukkan Hasil Analisis Jalur ke Aslab:**
   * Di Wireshark Dilla, klik menu bagian atas: **Statistics** ➡️ **Conversations**.
   * Pilih tab **TCP**.
   * *Penjelasan ke Aslab:* Tunjukkan tabel tersebut dan jelaskan bahwa IP Arrum (Client) hanya berinteraksi/bertukar paket dengan IP Dilla (Proxy), dan IP Dilla yang meneruskan pembicaraan ke IP Chila (Server). Ini adalah bukti otentik bahwa topologi *Proxy Server* kelompok kalian bekerja 100% sempurna di layer jaringan.