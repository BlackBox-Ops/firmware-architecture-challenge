# Smart Bay Lighting Automation - Technical Proposal

## 1. Proposed Architecture
Sistem ini menggunakan arsitektur **Hybrid-Edge IoT** untuk menjamin operasional tetap berjalan meskipun koneksi internet tidak stabil.
* **Device Layer:** ESP32-S3 berbasis ESP-IDF yang mengontrol Smart Relay secara langsung.
* **Edge/Local Layer:** Local Gateway (Raspberry Pi/Industrial PC) yang menjalankan Docker dengan MQTT Broker (Mosquitto) dan Redis sebagai local state cache.
* **Cloud Layer:** Backend Service (Node.js/Go) dan PostgreSQL sebagai database utama untuk manajemen booking jangka panjang.

## 2. Communication Protocol: MQTT
Protokol MQTT dipilih karena karakteristiknya yang *lightweight* dan *stateful*, sangat cocok untuk kondisi jaringan yang tidak stabil:
* **QoS 1 (At Least Once):** Memastikan setiap instruksi "Switch" terkirim dan diterima oleh relay.
* **Retained Messages:** Status terakhir lampu disimpan di Broker. Jika relay mengalami *reboot*, ia akan segera kembali ke status terakhir (ON/OFF) tanpa menunggu instruksi baru dari Cloud.
* **Last Will and Testament (LWT):** Memberikan sinyal instan ke Backend jika perangkat kehilangan koneksi secara mendadak.

## 3. Event Flow
Alur komunikasi diatur secara asinkronus untuk efisiensi:
1.  **booking_started:** User melakukan check-in -> API `POST /v1/bookings/start` dipanggil -> Backend update DB & Redis -> Kirim pesan MQTT `ON`.
2.  **booking_extended:** User memperpanjang waktu -> API `PATCH /v1/bookings/{id}/extend` -> Backend memperbarui **TTL (Time to Live)** di Redis agar lampu tidak mati saat jadwal asli habis.
3.  **booking_ended:** Waktu habis atau check-out -> Backend kirim pesan MQTT `OFF` -> Update DB status menjadi 'COMPLETED'.

## 4. Failure Handling & Reliability
Strategi untuk menangani berbagai kegagalan teknis:
* **Internet Down:** Local Gateway bertindak sebagai *fallback*. Ia menyimpan *local schedule* dan tetap bisa mengeksekusi perintah ON/OFF tanpa akses ke Cloud.
* **Device Reboot:** Menggunakan kombinasi MQTT Persistent Session dan Retained Messages untuk *self-healing* status relay.
* **Duplicate Messages (Idempotency):** Firmware didesain untuk mengecek status relay saat ini sebelum melakukan aksi fisik (jika sudah ON dan terima pesan ON, maka diabaikan).
* **Clock Mismatch:** Sinkronisasi waktu dilakukan secara lokal ke Gateway menggunakan protokol NTP lokal, sehingga jadwal tetap akurat meski internet mati.

## 5. State Management Strategy
Manajemen status dibagi menjadi tiga lapisan:
* **PostgreSQL:** *Source of Truth* permanen untuk kebutuhan audit, laporan keuangan, dan histori user.
* **Redis:** *High-speed state store* untuk sinkronisasi status real-time antara Cloud dan Local Gateway.
* **Firmware State:** ESP32 secara berkala mengirimkan *heartbeat* dan status relay ke MQTT topic `state/` untuk memastikan sinkronisasi antara kondisi fisik dan database.
