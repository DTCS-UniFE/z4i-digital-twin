import os
import random
import signal
import time
from threading import Event

import paho.mqtt.client as mqtt

mqtt_broker_address = os.getenv("MQTT_BROKER_ADDRESS", "localhost")
mqtt_broker_port = int(os.getenv("MQTT_BROKER_PORT", 1883))

stop_event = Event()


def handle_shutdown_signal(signum, _):
    print(f"Segnale {signum} ricevuto, terminazione in corso...")
    stop_event.set()


# SIGINT (anche CTRL-C)
signal.signal(signal.SIGINT, handle_shutdown_signal)
# SIGTERM (lo manda Docker ai container)
signal.signal(signal.SIGTERM, handle_shutdown_signal)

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


def generate_message():
    # status = random.choice(["OK", "FAIL", "WARN"])
    # Mandiamo solo il machine status che è più carino da vedere sull'interfaccia
    machine_status = random.choices(
        population=["RUNNING", "ERROR", "SETUP", "warning", "alert"],
        weights=[0.6, 0.1, 0.1, 0.1, 0.1],
        k=1,
    )[0]
    value = random.uniform(0, 100)
    device_id = f"MN-{random.randint(1, 10):03d}"
    operator_id = f"OP-{random.randint(1, 50)}"
    timestamp = int(time.time())

    return f"machine_status: {machine_status} - value: {value:.2f} - device_id: {device_id} - operator_id: {operator_id} - timestamp: {timestamp}"


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "mqtt-publisher")


while True:
    try:
        client.connect(mqtt_broker_address, mqtt_broker_port, 60)
        print("MQTT broker connected")
        break
    except Exception as e:
        print(
            f"Can't connect to MQTT broker at {mqtt_broker_address}:{mqtt_broker_port}, retrying..."
        )
        time.sleep(3)

client.loop_start()

try:
    while not stop_event.is_set():
        for topic in topics:
            message = generate_message()
            # print(f"Publishing on {topic}: {message}")
            client.publish(topic, message)
            stop_event.wait(timeout=0.5)
        stop_event.wait(timeout=3)
except Exception as e:
    print("Errore!", e)
finally:
    print("MQTT publisher shutdown...")
    client.loop_stop()
    client.disconnect()
