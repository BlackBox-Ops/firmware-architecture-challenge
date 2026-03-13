// Saat pesan MQTT diterima
void on_mqtt_message_received(char* topic, char* payload) {
    // Parse JSON
    JSON_Object booking = parse_json(payload);

    // Ambil status target (misal backend kirim command: "ON")
    string command = booking.get_string("command");
    string current_booking_id = booking.get_string("booking_id");

    if (command == "ON") {
        if (relay_is_off() || current_processed_id != current_booking_id) {
            turn_relay_on();
            update_state_to_cloud("ON");
            current_processed_id = current_booking_id; // Simpan ID untuk Idempotency
        }
    } else if (command == "OFF") {
        if (relay_is_on()) {
            turn_relay_off();
            update_state_to_cloud("OFF");
        }
    }
}
