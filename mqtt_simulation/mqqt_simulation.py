import paho.mqtt.client as mqtt
import json
import time

# Konfigurasi Broker HiveMQ
BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC_CMND = "venue/golf/bay-07/light/cmnd"
TOPIC_STATE = "venue/golf/bay-07/light/state"

# Variabel internal perangkat untuk Idempotensi
last_processed_booking_id = None
relay_status = "OFF"

def on_connect(client, userdata, flags, rc):
    print(f"Terhubung ke Broker dengan kode: {rc}")
    # Subscribe ke topik command
    client.subscribe(TOPIC_CMND)

def on_message(client, userdata, msg):
    global last_processed_booking_id, relay_status
    
    payload = json.loads(msg.payload.decode())
    booking_id = payload.get("booking_id")
    event = payload.get("event")
    
    print(f"\n[DEVICE] Pesan diterima: {event} ({booking_id})")

    # LOGIKA IDEMPOTENSI
    if booking_id == last_processed_booking_id:
        print(f"[IDEMPOTENCY] Booking ID {booking_id} sudah diproses. Mengabaikan perintah fisik.")
    else:
        # Proses Perintah
        if event == "booking_started":
            relay_status = "ON"
            print(">>> [HARDWARE] Relay dinyalakan (GPIO HIGH)")
        elif event == "booking_ended":
            relay_status = "OFF"
            print(">>> [HARDWARE] Relay dimatikan (GPIO LOW)")
        
        # Update State
        last_processed_booking_id = booking_id
        client.publish(TOPIC_STATE, json.dumps({"status": relay_status, "booking_id": booking_id}))
        print(f"[DEVICE] State diupdate ke Cloud: {relay_status}")

# Inisialisasi Client
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, PORT, 60)

# Jalankan loop di background
client.loop_start()

try:
    print("Simulator Berjalan... Mengirim simulasi pesan dari Backend dalam 3 detik...")
    time.sleep(3)

    # SIMULASI BACKEND MENGIRIM PESAN
    test_payload = {
        "event": "booking_started",
        "booking_id": "abc-123",
        "bay_id": "bay-07",
        "start_time": "2026-03-01T10:00:00Z"
    }
    
    print("\n[BACKEND] Mengirim perintah Start Booking...")
    client.publish(TOPIC_CMND, json.dumps(test_payload))
    
    time.sleep(5)
    
    print("\n[BACKEND] Mengirim pesan DUPLIKAT (Tes Idempotensi)...")
    client.publish(TOPIC_CMND, json.dumps(test_payload))

    time.sleep(5)
    print("\nSimulator selesai. Tekan Ctrl+C untuk keluar.")
    while True:
        time.sleep(1)

except KeyboardInterrupt:
    print("\nBerhenti...")
    client.disconnect()
