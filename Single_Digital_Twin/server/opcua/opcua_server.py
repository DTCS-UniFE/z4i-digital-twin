import random
import signal
import string
import time

from opcua import Server, ua
from opcua.server.user_manager import UserManager

UPDATE_TIME = 5.0

stop = False


def handle_shutdown_signal(signum, _):
    global stop
    print(f"Segnale {signum} ricevuto, terminazione in corso...")
    stop = True


# SIGINT (anche CTRL-C)
signal.signal(signal.SIGINT, handle_shutdown_signal)
# SIGTERM (lo manda Docker ai container)
signal.signal(signal.SIGTERM, handle_shutdown_signal)


def create_variable(server, namespace_idx, nodeid_str, name, initial_value=0):
    nodeid = ua.NodeId(nodeid_str, namespace_idx, ua.NodeIdType.String)
    variable = server.nodes.objects.add_variable(nodeid, name, initial_value)
    variable.set_writable(False)
    return variable


# Per autenticazione
class UserManager:
    def __init__(self):
        # Dizionario con utenti e password (UaRead / UaRead)
        self.users = {"UaRead": "UaRead"}

    def is_valid_user(self, username, password):
        return self.users.get(username) == password

    def user_manager(self, isession, username, password):
        print(f"Tentativo di accesso: {username}")
        if self.is_valid_user(username, password):
            print("Accesso consentito")
            return True
        print("Accesso negato")
        return False


def start_custom_opcua_server():
    server = Server()
    server.set_endpoint("opc.tcp://0.0.0.0:4840")

    # Imposta le policy di sicurezza
    server.set_security_policy(
        [
            ua.SecurityPolicyType.Basic256Sha256_SignAndEncrypt,
        ]
    )

    # Certificati (generati nel Dockerfile)
    server.load_certificate("./certs/server-cert.der")
    server.load_private_key("./certs/server-key.der")

    user_manager = UserManager()

    server.set_security_IDs(["Basic256Sha256"])
    server.user_manager.set_user_manager(user_manager.user_manager)

    namespace_uri = "http://your.machine.namespace"
    idx = server.register_namespace(namespace_uri)

    # Lista di variabili: (NodeId stringa, nome leggibile)
    nodes_info = []

    # Status
    for i in range(1, 6):
        nodes_info.append((f"/Nck/MachineAxis/status[{i}]", f"status{i}"))

    # cmdToolBasePos
    for i in range(1, 6):
        nodes_info.append((f"/Nck/MachineAxis/cmdToolBasePos[{i}]", f"cmd_Base_pos{i}"))

    # actToolBasePos
    for i in range(1, 6):
        nodes_info.append((f"/Nck/MachineAxis/actToolBasePos[{i}]", f"act_Base_pos{i}"))

    # lag
    for i in range(1, 6):
        nodes_info.append((f"/Channel/MachineAxis/lag[{i}]", f"lag{i}"))

    # vaPower
    for i in range(1, 6):
        nodes_info.append((f"/Channel/MachineAxis/vaPower[{i}]", f"vaPower{i}"))

    # vaTorque, aaVactM
    nodes_info.extend(
        [
            ("/Channel/MachineAxis/vaTorque", "vaTorque"),
            ("/Channel/MachineAxis/aaVactM", "vel_ax"),
        ]
    )

    # cmdFeedRate
    for i in range(1, 6):
        nodes_info.append(
            (f"/Channel/GeometricAxis/cmdFeedRate[{i}]", f"cmd_Feed_rate{i}")
        )

    # actFeedRate
    for i in range(1, 6):
        nodes_info.append(
            (f"/Channel/GeometricAxis/actFeedRate[{i}]", f"act_Feed_Rate{i}")
        )

    # Stato programma e info
    nodes_info.extend(
        [
            ("/Channel/State/progStatus", "stato_programma"),
            ("/Channel/ProgramInfo/progName", "nome_programma"),
            ("/Channel/ProgramInfo/workPName", "dir_name"),
            ("/Channel/ProgramInfo/actPartProgram", "prog_code"),
            ("/Channel/State/actProgNetTime", "esec_time"),
            ("/Channel/State/oldProgNetTime", "old_prog_esec_time"),
        ]
    )

    # Spindle
    nodes_info.extend(
        [
            ("/Channel/Spindle/cmdSpeed", "vel_M_impostata"),
            ("/Channel/Spindle/actSpeed", "vel_M_effettiva"),
            ("/Channel/Spindle/driveLoad", "carico"),
            ("/Plc/IW368", "temperatura"),
        ]
    )

    # Alarms
    nodes_info.append(("/Nck/State/numAlarms", "num_alarm"))

    # Crea tutte le variabili nel server
    variables = []
    for nodeid_str, name in nodes_info:
        var = create_variable(server, idx, nodeid_str, name)
        variables.append(var)

    server.start()
    print("Server OPC UA avviato su opc.tcp://0.0.0.0:4840")

    try:
        while not stop:
            for var in variables:
                var_name = var.get_display_name().Text
                if "stato_programma" in var_name:
                    var.set_value(random.choice(["OK", "FAIL", "WARN", "SUCCESS"]))
                elif "nome_programma" in var_name:
                    var.set_value(random.choice(["Main", "Setup", "Drill", "None"]))
                elif "dir_name" in var_name:
                    var.set_value(
                        "/tmp/wrk/"
                        + "".join(
                            [random.choice(string.ascii_lowercase) for _ in range(5)]
                        )
                    )
                elif "temperatura" in var_name:
                    var.set_value(random.randint(30, 80))
                elif "status" in var_name:
                    var.set_value(random.choice([0, 1]))
                elif "prog_code" in var_name:
                    var.set_value("O1234")
                elif "time" in var_name:
                    var.set_value(random.uniform(0.0, 1000.0))
                elif "num_alarm" in var_name:
                    var.set_value(random.randint(0, 5))
                else:
                    var.set_value(round(random.uniform(0.0, 100.0), 2))

            time.sleep(UPDATE_TIME)
    except Exception as e:
        print("Errore!", e)
        print("Arresto server...")
    finally:
        server.stop()


if __name__ == "__main__":
    start_custom_opcua_server()
