import json
import os
import time
from threading import Event

import paho.mqtt.client as mqtt

# Configurazione del broker MQTT
# Inserire indirizzo IP SISMA
broker_address = os.getenv("MQTT_BROKER_ADDRESS", "localhost")
# Inserire porta del broker SISMA
broker_port = int(os.getenv("MQTT_BROKER_PORT", 1883))


topics = [
    "IODIAG_ENV",
    "IODIAG_SENSORS",
    "IODIAG_AIR",
    "IODIAG_GAS",
    "IODIAG_O2MANAGER",
    "IODIAG_FILTER",
    "IODIAG_PREHEATING",
    "MOTORDIAG_WORK_CHAMBER",
    "MOTORDIAG_SUPPLY1_CHAMBER",
    "MOTORDIAG_SUPPLY2_CHAMBER",
    "MOTORDIAG_COATER",
    "MEM_USAGE",
    "IODIAG_OVERFLOWBIN",
    "IODIAG_LASER",
]


class MqttClient:
    def __init__(self):
        self.client = mqtt.Client()
        self.all_messages = {}  # Dizionario unico per contenere tutti i dati
        self.received_messages_count = 0
        self.total_messages_count = len(topics)  # Calcola automaticamente il totale

    # Funzione per elaborare il messaggio e salvarlo come dizionario
    def process_message(self, message):
        message_parts = message.split(" - ")
        data = {}

        for part in message_parts:
            key_value = part.split(": ")
            if len(key_value) == 2:
                key, value = key_value
                data[key] = value

        return data

    # Funzione per salvare l'oggetto JSON unico nel buffer per tutti i topics
    def save_message_to_buffer(self, topic, message):
        json_data = self.process_message(message)
        self.all_messages[topic] = json_data  # Salva i dati nel dizionario complessivo

    # Callback richiamata alla ricezione di un messaggio
    def on_message(self, client, userdata, message):
        topic = message.topic
        payload = message.payload.decode("utf-8")

        # Salvataggio del messaggio nel buffer unico
        self.save_message_to_buffer(topic, payload)

        self.received_messages_count += 1

        # Controlla se sono stati ricevuti tutti i messaggi
        if self.received_messages_count == self.total_messages_count:
            # print(
            #    "Tutti i messaggi sono stati ricevuti.", json.dumps(self.all_messages)
            # )
            self.update_current_state()
            self.received_messages_count = 0

    # Aggiornamento dello stato attuale copiando il contenuto del buffer
    def update_current_state(self):
        self.current_state = self.all_messages.copy()

    # Avvio del client MQTT
    def start(self, stop_event: Event):
        # Configurazione delle callback
        self.client.on_message = self.on_message

        # Connessione al broker MQTT
        self.client.connect(broker_address, broker_port)

        # Iscrizione ai topic
        for topic in topics:
            self.client.subscribe(topic)

        # Avvio del loop del client MQTT
        self.client.loop_start()

        while not stop_event.is_set():
            stop_event.wait()

        print("MQTT client shutdown...")
        self.client.disconnect()
        self.client.loop_stop()
