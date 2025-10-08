import datetime
import os
import threading
import time

from opcua import Client

# Inserire indirizzo DMG
indirizzo_ip = os.getenv("OPCUA_ADDRESS", "opc.tcp://localhost:4840")

client_app_uri = (
    os.getenv("OPCUA_CLIENT_URI", "urn:my-client-app:opcua:client1")
    or "urn:my-client-app:opcua:client1"
)

client = Client(indirizzo_ip)

# Update time DMG sdt
UPDATE_TIME = 1

# Definizione delle variabili globali per i dati
stato_mandrino = {}
stato_assi = {}
stato_macchina = {}
stato_allarmi = {}


# Funzione per connettersi al server OPC UA e misurare il tempo di connessione
def connect_client():
    start_time = time.time()
    try:
        # Configura il client OPC UA
        client.set_security_string(
            "Basic256Sha256,SignAndEncrypt,public-cert.der,prikey.der"
        )
        client.application_uri = client_app_uri
        # Inserire utente e password client DMG
        client.set_user("UaRead")
        client.set_password("UaRead")
        client.secure_channel_timeout = 10000
        client.session_timeout = 10000
        client.connect()
        end_time = time.time()
        connection_time = end_time - start_time
        print(
            f"Tempo di connessione al server OPC UA '{indirizzo_ip}': "
            f"{connection_time:.20f} secondi"
        )
        return client
    except Exception as e:
        print(
            f"Errore durante la connessione al server OPC UA '{indirizzo_ip}': {str(e)}"
        )
        print(e, type(e))
        return None


def disconnect_client(client):
    try:
        client.disconnect()
        print("Client OPC UA disconnesso correttamente.")
    except Exception as e:
        print(f"Errore durante la disconnessione del client OPC UA: {str(e)}")


def assi_to_dict(client):
    start_time = datetime.datetime.now()
    # stato asse
    status_1 = client.get_node("ns=2;s=/Nck/MachineAxis/status[1]")
    status_2 = client.get_node("ns=2;s=/Nck/MachineAxis/status[2]")
    status_3 = client.get_node("ns=2;s=/Nck/MachineAxis/status[3]")
    status_4 = client.get_node("ns=2;s=/Nck/MachineAxis/status[4]")
    status_5 = client.get_node("ns=2;s=/Nck/MachineAxis/status[5]")

    # assi macchina------posizione impostata dell'asse
    cmd_base_pos_1 = client.get_node("ns=2;s=/Nck/MachineAxis/cmdToolBasePos[1]")
    cmd_base_pos_2 = client.get_node("ns=2;s=/Nck/MachineAxis/cmdToolBasePos[2]")
    cmd_base_pos_3 = client.get_node("ns=2;s=/Nck/MachineAxis/cmdToolBasePos[3]")
    cmd_base_pos_4 = client.get_node("ns=2;s=/Nck/MachineAxis/cmdToolBasePos[4]")
    cmd_base_pos_5 = client.get_node("ns=2;s=/Nck/MachineAxis/cmdToolBasePos[5]")

    # assi macchina------posizione effettiva dell'asse
    act_base_pos_1 = client.get_node("ns=2;s=/Nck/MachineAxis/actToolBasePos[1]")
    act_base_pos_2 = client.get_node("ns=2;s=/Nck/MachineAxis/actToolBasePos[2]")
    act_base_pos_3 = client.get_node("ns=2;s=/Nck/MachineAxis/actToolBasePos[3]")
    act_base_pos_4 = client.get_node("ns=2;s=/Nck/MachineAxis/actToolBasePos[4]")
    act_base_pos_5 = client.get_node("ns=2;s=/Nck/MachineAxis/actToolBasePos[5]")

    # assi macchina------Errore di inseguimento  della posizione [X,Y,Z,C,A]
    lag_1 = client.get_node("ns=2;s=/Channel/MachineAxis/lag[1]")
    lag_2 = client.get_node("ns=2;s=/Channel/MachineAxis/lag[2]")
    lag_3 = client.get_node("ns=2;s=/Channel/MachineAxis/lag[3]")
    lag_4 = client.get_node("ns=2;s=/Channel/MachineAxis/lag[4]")
    lag_5 = client.get_node("ns=2;s=/Channel/MachineAxis/lag[5]")

    # assi macchina------potenza motrice [X,Y,Z,C,A]
    va_power_1 = client.get_node("ns=2;s=/Channel/MachineAxis/vaPower[1]")
    va_power_2 = client.get_node("ns=2;s=/Channel/MachineAxis/vaPower[2]")
    va_power_3 = client.get_node("ns=2;s=/Channel/MachineAxis/vaPower[3]")
    va_power_4 = client.get_node("ns=2;s=/Channel/MachineAxis/vaPower[4]")
    va_power_5 = client.get_node("ns=2;s=/Channel/MachineAxis/vaPower[5]")

    # Setpoint coppia motrice
    va_torque = client.get_node("ns=2;s=/Channel/MachineAxis/vaTorque")

    # Velocità dell'asse nel sistema di coordinate macchina
    vel_ax = client.get_node("ns=2;s=/Channel/MachineAxis/aaVactM")

    # assi macchina------avanzamento asse impostato [X,Y,Z,C,A]
    cmd_feed_rate_1 = client.get_node("ns=2;s=/Channel/GeometricAxis/cmdFeedRate[1]")
    cmd_feed_rate_2 = client.get_node("ns=2;s=/Channel/GeometricAxis/cmdFeedRate[2]")
    cmd_feed_rate_3 = client.get_node("ns=2;s=/Channel/GeometricAxis/cmdFeedRate[3]")
    cmd_feed_rate_4 = client.get_node("ns=2;s=/Channel/GeometricAxis/cmdFeedRate[4]")
    cmd_feed_rate_5 = client.get_node("ns=2;s=/Channel/GeometricAxis/cmdFeedRate[5]")

    # assi macchina------avanzamento asse effettivo [X,Y,Z,C,A]
    act_feed_rate_1 = client.get_node("ns=2;s=/Channel/GeometricAxis/actFeedRate[1]")
    act_feed_rate_2 = client.get_node("ns=2;s=/Channel/GeometricAxis/actFeedRate[2]")
    act_feed_rate_3 = client.get_node("ns=2;s=/Channel/GeometricAxis/actFeedRate[3]")
    act_feed_rate_4 = client.get_node("ns=2;s=/Channel/GeometricAxis/actFeedRate[4]")
    act_feed_rate_5 = client.get_node("ns=2;s=/Channel/GeometricAxis/actFeedRate[5]")

    # get_value sul nodo e stampa del valore--stato asse
    s_1 = status_1.get_value()
    s_2 = status_2.get_value()
    s_3 = status_3.get_value()
    s_4 = status_4.get_value()
    s_5 = status_5.get_value()

    # get_value sul nodo e stampa del valore--posizione impostata
    c_1 = cmd_base_pos_1.get_value()
    c_2 = cmd_base_pos_2.get_value()
    c_3 = cmd_base_pos_3.get_value()
    c_4 = cmd_base_pos_4.get_value()
    c_5 = cmd_base_pos_5.get_value()

    # get_value sul nodo e stampa del valore--posizione effettiva
    a_1 = act_base_pos_1.get_value()
    a_2 = act_base_pos_2.get_value()
    a_3 = act_base_pos_3.get_value()
    a_4 = act_base_pos_4.get_value()
    a_5 = act_base_pos_5.get_value()

    # get_value sul nodo e stampa del valore--errore di inseguimento
    e_1 = lag_1.get_value()
    e_2 = lag_2.get_value()
    e_3 = lag_3.get_value()
    e_4 = lag_4.get_value()
    e_5 = lag_5.get_value()

    # get_value sul nodo e stampa del valore--potenza motrice
    v_1 = va_power_1.get_value()
    v_2 = va_power_2.get_value()
    v_3 = va_power_3.get_value()
    v_4 = va_power_4.get_value()
    v_5 = va_power_5.get_value()

    # get_value sul nodo e stampa del valore--set point coppia motrice
    vt = va_torque.get_value()

    # get_value sul nodo e stampa del valore--velocità asse nel sistema
    vel_ax = vel_ax.get_value()

    # get_value sul nodo e stampa del valore--avanzamento asse impostato
    cm_1 = cmd_feed_rate_1.get_value()
    cm_2 = cmd_feed_rate_2.get_value()
    cm_3 = cmd_feed_rate_3.get_value()
    cm_4 = cmd_feed_rate_4.get_value()
    cm_5 = cmd_feed_rate_5.get_value()

    # get_value sul nodo e stampa del valore--avanzamento asse effettivo
    ac_1 = act_feed_rate_1.get_value()
    ac_2 = act_feed_rate_2.get_value()
    ac_3 = act_feed_rate_3.get_value()
    ac_4 = act_feed_rate_4.get_value()
    ac_5 = act_feed_rate_5.get_value()

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_assi = {
        "Stato": "Assi",
        "stato asse X": s_1,
        "stato asse Y": s_2,
        "stato asse Z": s_3,
        "stato asse C": s_4,
        "stato asse A": s_5,
        "posizione impostata asse X": c_1,
        "posizione impostata asse Y": c_2,
        "posizione impostata asse Z": c_3,
        "posizione impostata asse C": c_4,
        "posizione impostata asse A": c_5,
        "posizione effettiva asse X": a_1,
        "posizione effettiva asse Y": a_2,
        "posizione effettiva asse Z": a_3,
        "posizione effettiva asse C": a_4,
        "posizione effettiva asse A": a_5,
        "errore inseguimento asse X": e_1,
        "errore inseguimento asse Y": e_2,
        "errore inseguimento asse Z": e_3,
        "errore inseguimento asse C": e_4,
        "errore inseguimento asse A": e_5,
        "potenza motrice asse X": v_1,
        "potenza motrice asse Y": v_2,
        "potenza motrice asse Z": v_3,
        "potenza motrice asse C": v_4,
        "potenza motrice asse A": v_5,
        "valore set point coppia motrice": vt,
        "velocita asse nel sistema": vel_ax,
        "avanzamento impostato asse X": cm_1,
        "avanzamento impostato asse Y": cm_2,
        "avanzamento impostato asse Z": cm_3,
        "avanzamento impostato asse C": cm_4,
        "avanzamento impostato asse A": cm_5,
        "avanzamento effettivo asse X": ac_1,
        "avanzamento effettivo asse Y": ac_2,
        "avanzamento effettivo asse Z": ac_3,
        "avanzamento effettivo asse C": ac_4,
        "avanzamento effettivo asse A": ac_5,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_assi


def status_to_dict(client):
    start_time = datetime.datetime.now()

    stato_programma = client.get_node("ns=2;s=/Channel/State/progStatus")
    nome_programma = client.get_node("ns=2;s=/Channel/ProgramInfo/progName")
    dir_name = client.get_node("ns=2;s=/Channel/ProgramInfo/workPName")
    prog_code = client.get_node("ns=2;s=/Channel/ProgramInfo/actPartProgram")
    esec_time = client.get_node("ns=2;s=/Channel/State/actProgNetTime")
    old_prog_esec_time = client.get_node("ns=2;s=/Channel/State/oldProgNetTime")

    s_1 = stato_programma.get_value()
    s_2 = nome_programma.get_value()
    s_3 = dir_name.get_value()
    s_4 = prog_code.get_value()
    s_5 = esec_time.get_value()
    s_6 = old_prog_esec_time.get_value()

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_status = {
        "Stato": "Macchina",
        "stato": s_1,
        "nome programma": s_2,
        "cartella programma": s_3,
        "codice programma": s_4,
        "tempo esecuzione programma": s_5,
        "tempo esecuzione vecchio programma": s_6,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_status


def mandrino_to_dict(client):
    start_time = datetime.datetime.now()
    vel_m_impostata = client.get_node("ns=2;s=/Channel/Spindle/cmdSpeed")
    vel_m_effettiva = client.get_node("ns=2;s=/Channel/Spindle/actSpeed")
    carico = client.get_node("ns=2;s=/Channel/Spindle/driveLoad")
    temperatura = client.get_node("ns=2;s=/Plc/IW368")

    vel_impostata = vel_m_impostata.get_value()

    vel_effettiva = vel_m_effettiva.get_value()
    carico_m = carico.get_value()
    temp = temperatura.get_value()

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_mand = {
        "Stato": "Mandrino",
        "velocita impostata": vel_impostata,
        "velocita effettiva": vel_effettiva,
        "carico": carico_m,
        "temperatura": temp,
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_mand


def alarm_to_dict(client):
    start_time = datetime.datetime.now()
    num_alarm = client.get_node("ns=2;s=/Nck/State/numAlarms")
    # num_alarm_accensione = client.get_node("ns=2;s=/Nck/sequencedAlarms/alarmNo")
    # crit_alarm = client.get_node("ns=2;s=/Nck/sequencedAlarms/clearInfo")
    # alarm = client.get_node("ns=2;s=/Nck/sequencedAlarms/textIndex")

    alarm_number = num_alarm.get_value()
    # nalarm_acc=num_alarm_accensione.get_value()
    # c_alarm=crit_alarm.get_value()
    # alrm=alarm.get_value()

    end_time = datetime.datetime.now()
    delta = str(end_time - start_time)
    # formatted_date = int(end_time.timestamp()).strftime("%Y-%m-%d %H:%M:%S")
    formatted_date = int(end_time.timestamp())

    data_alarm = {
        "Stato": "Allarmi",
        "numero allarmi in sospeso": alarm_number,
        # "numero allarmi all accensione": nalarm_acc,
        # "criterio di riconoscimento allarme": c_alarm,
        # "allarme macchina": alrm
        "tempo di accesso alle variabili": delta,
        "timestamp": formatted_date,
    }

    return data_alarm


# Funzione per l'aggiornamento dei dati
def update_data(client: Client, stop_event: threading.Event):
    global stato_mandrino, stato_assi, stato_macchina, stato_allarmi

    while not stop_event.is_set():
        # Aggiornamento dei dati del mandrino
        stato_mandrino = mandrino_to_dict(client)
        # Aggiornamento dei dati degli assi
        stato_assi = assi_to_dict(client)
        # Aggiornamento dello stato della macchina
        stato_macchina = status_to_dict(client)
        # Aggiornamento dei dati degli allarmi
        stato_allarmi = alarm_to_dict(client)
        # time.sleep(UPDATE_TIME)
        stop_event.wait(timeout=UPDATE_TIME)

    print("OPCUA client shutdown...")
    client.disconnect()
    client.close_session()


# Funzione per ottenere i dati del mandrino
def get_dmg_data():
    with client_lock:
        return (
            stato_mandrino,
            stato_assi,
            stato_macchina,
            stato_allarmi,
        )


# Funzione per ottenere i dati del mandrino
def get_spindle_data():
    with client_lock:
        return stato_mandrino


# Funzione per ottenere i dati degli assi
def get_axes_data():
    with client_lock:
        return stato_assi


# Funzione per ottenere lo stato della macchina
def get_status_data():
    with client_lock:
        return stato_macchina


# Funzione per ottenere i dati degli allarmi
def get_alarm_data():
    with client_lock:
        return stato_allarmi


client_lock = threading.Lock()
