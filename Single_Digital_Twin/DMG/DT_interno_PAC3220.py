import datetime
import os
import threading
import time

from pymodbus.client import ModbusTcpClient

# Indirizzo IP del dispositivo PAC3220
# Inserire indirizzo IP Sensore energetico Siemens per DMG
indirizzo_ip = os.getenv("MODBUS_HOST", "localhost")
modbus_port = int(os.getenv("MODBUS_PORT", "502"))

# Parametri della richiesta
count = 2  # Numero di registri da leggere
unit = 1  # Unità Modbus dispositivo

# Update time DMG sdt
UPDATE_TIME = 1


# funzione per connettersi al dispositivo modbus
def connect_client_modbus():
    start_time = time.time()
    try:
        # Creazione di un client Modbus TCP
        client = ModbusTcpClient(indirizzo_ip, port=modbus_port)
        # Connessione al dispositivo
        client.connect()
        end_time = time.time()
        connection_time = end_time - start_time
        print(f"Tempo di connessione al server Modbus: {connection_time:.20f} secondi")
        return client
    except Exception as e:
        print(f"Errore durante la connessione al server Modbus: {str(e)}")
        return None


###################
# DATI - VOLTAGES #
###################


def voltages_to_json(client: ModbusTcpClient):
    start_time = datetime.datetime.now()
    # tensione
    voltage_l1_n = client.read_holding_registers(30005, count=count, device_id=unit)
    voltage_l2_n = client.read_holding_registers(30007, count=count, device_id=unit)
    voltage_l3_n = client.read_holding_registers(30009, count=count, device_id=unit)
    voltage_l1_l2 = client.read_holding_registers(30011, count=count, device_id=unit)
    voltage_l2_l3 = client.read_holding_registers(30013, count=count, device_id=unit)
    voltage_l3_l1 = client.read_holding_registers(30015, count=count, device_id=unit)

    v_l1_n = client.convert_from_registers(
        voltage_l1_n.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    v_l2_n = client.convert_from_registers(
        voltage_l2_n.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    v_l3_n = client.convert_from_registers(
        voltage_l3_n.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    v_l1_l2 = client.convert_from_registers(
        voltage_l1_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    v_l2_l3 = client.convert_from_registers(
        voltage_l2_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    v_l3_l1 = client.convert_from_registers(
        voltage_l3_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_tensione = {
        "Dati": "Tensione",
        "Unita di misura": "Volts",
        "Tensione L1-N": v_l1_n,
        "Tensione L2-N": v_l2_n,
        "Tensione L3-N": v_l3_n,
        "Tensione L1-L2": v_l1_l2,
        "Tensione L2-L3": v_l2_l3,
        "Tensione L3-L1": v_l3_l1,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_tensione


#########################
# [DATI - ACTIVE POWER] #
#########################


def active_power_to_json(client: ModbusTcpClient):
    start_time = datetime.datetime.now()
    # potenza attiva (active power)
    # potenza attiva L1
    ap_l1 = client.read_holding_registers(30029, count=count, device_id=unit)
    max_ap_l1 = client.read_holding_registers(30285, count=count, device_id=unit)
    min_ap_l1 = client.read_holding_registers(30541, count=count, device_id=unit)

    # decodifico e salvo i dati nelle variabili
    p_l1 = client.convert_from_registers(
        ap_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    max_p_l1 = client.convert_from_registers(
        max_ap_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    min_p_l1 = client.convert_from_registers(
        min_ap_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    # POTENZA ATTIVA L2
    ap_l2 = client.read_holding_registers(30031, count=count, device_id=unit)
    max_ap_l2 = client.read_holding_registers(30287, count=count, device_id=unit)
    min_ap_l2 = client.read_holding_registers(30543, count=count, device_id=unit)

    # decodifico e salvo i dati nelle variabili
    p_l2 = client.convert_from_registers(
        ap_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    max_p_l2 = client.convert_from_registers(
        max_ap_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    min_p_l2 = client.convert_from_registers(
        min_ap_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    # POTENZA ATTIVA L3
    ap_l3 = client.read_holding_registers(30033, count=count, device_id=unit)
    max_ap_l3 = client.read_holding_registers(30289, count=count, device_id=unit)
    min_ap_l3 = client.read_holding_registers(30545, count=count, device_id=unit)

    # decodifico e salvo i dati nelle variabili
    p_l3 = client.convert_from_registers(
        ap_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    max_p_l3 = client.convert_from_registers(
        max_ap_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    min_p_l3 = client.convert_from_registers(
        min_ap_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_potenza_attiva = {
        "Dati": "Potenza Attiva",
        "Unita di misura": "Watt",
        "Potenza attiva L1": p_l1,
        "Potenza attiva L1 max": max_p_l1,
        "potenza attiva L1 minima": min_p_l1,
        "Potenza attiva L2": p_l2,
        "Potenza attiva L2 max": max_p_l2,
        "potenza attiva L2 minima": min_p_l2,
        "Potenza attiva L3": p_l3,
        "Potenza attiva L3 max": max_p_l3,
        "potenza attiva L3 minima": min_p_l3,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_potenza_attiva


#########################
# DATI - REACTIVE POWER #
#########################


def reactive_power_to_json(client: ModbusTcpClient):
    start_time = datetime.datetime.now()
    # potenza reattiva (reactive power)
    # potenza reattiva L1
    rp_l1 = client.read_holding_registers(30035, count=count, device_id=unit)
    max_rp_l1 = client.read_holding_registers(30291, count=count, device_id=unit)
    min_rp_l1 = client.read_holding_registers(30547, count=count, device_id=unit)

    # decodifico e salvo i dati nelle variabili
    var_q1_l1 = client.convert_from_registers(
        rp_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    max_var_q1_l1 = client.convert_from_registers(
        max_rp_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    min_var_q1_l1 = client.convert_from_registers(
        min_rp_l1.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    # POTENZA ATTIVA L2
    rp_l2 = client.read_holding_registers(30037, count=count, device_id=unit)
    max_rp_l2 = client.read_holding_registers(30293, count=count, device_id=unit)
    min_rp_l2 = client.read_holding_registers(30549, count=count, device_id=unit)

    # decodifico e salvo i dati nelle variabili
    var_q1_l2 = client.convert_from_registers(
        rp_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    max_var_q1_l2 = client.convert_from_registers(
        max_rp_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    min_var_q1_l2 = client.convert_from_registers(
        min_rp_l2.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    # POTENZA ATTIVA L3
    rp_l3 = client.read_holding_registers(30039, count=count, device_id=unit)
    max_rp_l3 = client.read_holding_registers(30295, count=count, device_id=unit)
    min_rp_l3 = client.read_holding_registers(30551, count=count, device_id=unit)

    # decodifico e salvo i dati nelle variabili
    var_q1_l3 = client.convert_from_registers(
        rp_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    max_var_q1_l3 = client.convert_from_registers(
        max_rp_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )
    min_var_q1_l3 = client.convert_from_registers(
        min_rp_l3.registers, ModbusTcpClient.DATATYPE.FLOAT32, "big"
    )

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_potenza_reattiva = {
        "Dato": "Potenza Reattiva",
        "Unita di misura": "Volt-Ampere Reattivo (var)",
        "Potenza reattiva L1": var_q1_l1,
        "Potenza reattiva L1 max": max_var_q1_l1,
        "potenza reattiva L1 minima": min_var_q1_l1,
        "Potenza reattiva L2": var_q1_l2,
        "Potenza reattiva L2 max": max_var_q1_l2,
        "potenza reattiva L2 minima": min_var_q1_l2,
        "Potenza reattiva L3": var_q1_l3,
        "Potenza reattiva L3 max": max_var_q1_l3,
        "potenza reattiva L3 minima": min_var_q1_l3,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_potenza_reattiva


#########################
# DATA - ENERGY COUNTER #
#########################


def energy_counter_to_json(client: ModbusTcpClient):
    start_time = datetime.datetime.now()
    # potenza reattiva (reactive power)
    e_tot_import = client.read_holding_registers(801, count=count + 2, device_id=unit)
    e_tot_export = client.read_holding_registers(809, count=count + 2, device_id=unit)

    ap_tot_import = client.convert_from_registers(
        e_tot_import.registers, ModbusTcpClient.DATATYPE.UINT64, "big"
    )

    ap_tot_export = client.convert_from_registers(
        e_tot_export.registers, ModbusTcpClient.DATATYPE.UINT64, "big"
    )

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_energia = {
        "Dati": "Energia Totale",
        "Unita di misura": "Wh",
        "energia_totale_importata": ap_tot_import,
        "energia_totale_esportata": ap_tot_export,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_energia


#################
# [UPDATE DATA] #
#################

# Definizione delle variabili globali per i dati
stato_tensione = {}
stato_potenza_attiva = {}
stato_potenza_reattiva = {}
stato_energia = {}


# Funzione per l'aggiornamento dei dati
def update_modbus_data(client: ModbusTcpClient, stop_event: threading.Event):
    global stato_tensione, stato_potenza_attiva, stato_potenza_reattiva, stato_energia

    while not stop_event.is_set():
        # Aggiornamento dei dati della tensione
        stato_tensione = voltages_to_json(client)
        # Aggiornamento dei dati della potenza attiva
        stato_potenza_attiva = active_power_to_json(client)
        # Aggiornamento dei dati della potenza reattiva
        stato_potenza_reattiva = reactive_power_to_json(client)
        # Aggiornamento dei dati dell'energia
        stato_energia = energy_counter_to_json(client)

        stop_event.wait(timeout=UPDATE_TIME)

    print("Modbus client shutdown...")
    client.close()


# Funzione per ottenere i dati della tensione
def get_pac_data():
    with client_lock:
        return (
            stato_tensione,
            stato_potenza_attiva,
            stato_potenza_reattiva,
            stato_energia,
        )


# Funzione per ottenere i dati della tensione
def get_voltage_data():
    with client_lock:
        return stato_tensione


# Funzione per ottenere i dati della potenza attiva
def get_active_power_data():
    with client_lock:
        return stato_potenza_attiva


# Funzione per ottenere i dati della potenza reattiva
def get_reactive_power_data():
    with client_lock:
        return stato_potenza_reattiva


# Funzione per ottenere i dati dell'energia totale
def get_total_energy_data():
    with client_lock:
        return stato_energia


client_lock = threading.Lock()
