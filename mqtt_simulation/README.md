# Technical Assignment: Smart Bay Lighting Automation System
**Position:** IoT Engineer  
**Date:** March 13, 2026

---

## 1. System Architecture & Reliability
Sistem ini menggunakan arsitektur **Hybrid-Edge IoT** untuk menjamin operasional tetap berjalan meskipun koneksi internet tidak stabil.

### Architecture Components:
* **Device Layer:** ESP32-S3 berbasis ESP-IDF yang mengontrol Smart Relay secara fisik.
* **Edge/Local Layer:** Local Gateway (Raspberry Pi/Industrial PC) menjalankan Docker dengan MQTT Broker (Mosquitto) dan Redis sebagai local state cache.
* **Cloud Layer:** Backend Service (Node.js/Go) dan PostgreSQL sebagai database utama untuk manajemen data jangka panjang.

### Reliability Strategy:
* **PostgreSQL:** Digunakan sebagai *Source of Truth* permanen untuk audit dan histori.
* **Redis:** Digunakan untuk *high-speed state store* guna sinkronisasi status real-time dengan latensi rendah.
* **Offline Resilience:** Local Gateway menyimpan jadwal lokal (*local schedule*). Jika internet mati, Gateway tetap bisa mengeksekusi perintah ON/OFF secara mandiri.

---

## 2. MQTT Implementation & Device Strategy
Berdasarkan payload JSON yang diberikan, berikut adalah detail implementasinya:

### MQTT Topic Structure:
* `venue/golf/bay-07/light/cmnd` (Downlink): Backend mengirim instruksi ke perangkat.
* `venue/golf/bay-07/light/state` (Uplink): Perangkat melaporkan kondisi fisik (ON/OFF).
* `venue/golf/bay-07/light/status` (LWT): Sinyal ketersediaan perangkat (Online/Offline).

### Subscription & QoS:
* **QoS 1 (At Least Once):** Menjamin setiap instruksi booking sampai ke perangkat.
* **Persistent Session (Clean Session = False):** Broker menyimpan pesan saat perangkat diskonek dan mengirimkannya segera setelah terhubung kembali.
* **Retained Messages:** Status terakhir lampu disimpan di broker untuk pemulihan instan pasca-reboot.

---

## 3. Debugging & Troubleshooting Scenarios

### Problem 1: Light does not turn ON
**Order of Investigation:**
1.  **MQTT Layer:** Cek status koneksi perangkat di broker dan monitor topik `cmnd` menggunakan MQTT Explorer.
2.  **Logic Layer:** Cek Serial Log perangkat untuk memastikan JSON diterima dan diparsing dengan benar (cek kesesuaian `bay_id`).
3.  **Hardware Layer:** Jika log menunjukkan status "ON" tapi lampu mati, cek tegangan pada pin GPIO dan fungsionalitas modul relay.

### Problem 2: Light turns OFF 10 minutes early
**Root Causes & Validation:**
* **Clock Mismatch:** Cek sinkronisasi NTP pada perangkat. Jika selisih waktu terjadi, lampu akan mati mengikuti jam internal yang tidak akurat.
* **Early Termination Logic:** Audit log di sisi Backend untuk memastikan perintah `OFF` tidak dikirim prematur akibat bug kalkulasi durasi.
* **Validation Step:** Bandingkan timestamp pada pesan MQTT `OFF` dengan waktu lokal saat relay berubah menjadi LOW.

---

## 4. Networking & Scalability (20 Bays Setup)

### IP Management:
* **Strategy:** DHCP dengan **Static Reservation (IP-MAC Binding)**.
* **Reasoning:** Memudahkan manajemen tanpa perlu konfigurasi manual di setiap firmware. Pengelolaan terpusat di sisi Router memudahkan penggantian perangkat secara cepat.

### Monitoring & Remote Management:
* **Monitoring:** Menggunakan MQTT LWT untuk deteksi *real-time* perangkat offline dan Grafana untuk visualisasi uptime.
* **Remote Access:** Menggunakan VPN Tunnel (seperti WireGuard) atau Reverse Proxy pada Local Gateway untuk akses SSH dan troubleshooting jarak jauh.

### Multi-Venue Scaling:
* **Distributed Broker:** Setiap venue memiliki Broker lokal (Edge) untuk menghindari *single point of failure*.
* **Naming Convention:** Menggunakan `venue_id` unik pada setiap prefix topik MQTT untuk memisahkan trafik antar lokasi.

---

## 5. Core Implementation Logic (Summary)

### How Device State is Managed:
Status dikelola melalui **Dual-State Management**. Global state diatur oleh Cloud (Redis/DB), sedangkan status fisik dikelola firmware yang secara berkala mengirimkan *heartbeat* ke topik `state/` untuk memastikan sinkronisasi antara kondisi riil di lapangan dengan database.

### How Duplicate Processing is Prevented (Idempotency):
1.  **Booking ID Tracking:** Firmware menyimpan `booking_id` terakhir yang diproses ke dalam memori.
2.  **ID Comparison:** Setiap pesan baru yang masuk dibandingkan ID-nya. Jika sama, perintah diabaikan.
3.  **State Verification:** Sebelum mengubah GPIO, firmware mengecek status fisik pin saat ini. Jika sudah sesuai dengan permintaan (misal: diminta ON saat sudah ON), maka tidak ada aksi fisik yang dilakukan pada relay.

---
*Created by: [Alan Firdaus]*
