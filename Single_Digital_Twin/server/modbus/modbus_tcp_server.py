import random
import signal
import struct
import sys
import threading
import time

from pymodbus import ModbusDeviceIdentification
from pymodbus.datastore import ModbusDeviceContext, ModbusServerContext
from pymodbus.datastore.store import BaseModbusDataBlock
from pymodbus.server import StartTcpServer

UPDATE_TIME = 5.0


def handle_shutdown_signal(signum, _):
    print(f"Segnale {signum} ricevuto, terminazione in corso...")
    sys.exit(0)


# SIGINT (anche CTRL-C)
signal.signal(signal.SIGINT, handle_shutdown_signal)
# SIGTERM (lo manda Docker ai container)
signal.signal(signal.SIGTERM, handle_shutdown_signal)


# ---------- helpers di packing ----------
def f32_to_regs_be(value: float):
    b = struct.pack(">f", float(value))  # byte order big-endian
    # word order CD AB
    return [
        int.from_bytes(b[2:4], "big"),
        int.from_bytes(b[0:2], "big"),
    ]


def u64_to_regs_be(value: int):
    b = int(value).to_bytes(8, "big", signed=False)
    return [int.from_bytes(b[i : i + 2], "big") for i in range(0, 8, 2)]  # 4 registri


# ---------- data block con mappa indirizzi ----------
class MappedDataBlock(BaseModbusDataBlock):
    def __init__(self):
        # mappa: address -> valore 16-bit
        self.store = {}

    def getValues(self, address, count=1):
        return [self.store.get(address + i, 0) for i in range(count)]

    def setValues(self, address, values):
        for i, v in enumerate(values):
            self.store[address + i] = int(v) & 0xFFFF


# ---------- creazione contesto ----------
def create_context():
    hr_block = MappedDataBlock()
    store = ModbusDeviceContext(
        di=MappedDataBlock(),
        co=MappedDataBlock(),
        hr=hr_block,
        ir=MappedDataBlock(),
    )
    return ModbusServerContext(devices=store, single=True), hr_block


# ---------- scrittura nei registri ----------
def write_f32(hr, address, value):
    hi, lo = f32_to_regs_be(value)
    hr.setValues(address, [hi, lo])


def write_u64(hr, address, value):
    regs = u64_to_regs_be(value)
    hr.setValues(address, regs)


# ---------- aggiornamento ciclico dei valori ----------
def updater(hr):
    # indirizzi come nel client
    # 6 float (12 registri)
    VOLT_ADDRS = [
        30005,
        30007,
        30009,
        30011,
        30013,
        30015,
    ]
    # 9 float
    AP_ADDRS = [
        30029,
        30285,
        30541,
        30031,
        30287,
        30543,
        30033,
        30289,
        30545,
    ]
    # 9 float
    RP_ADDRS = [
        30035,
        30291,
        30547,
        30037,
        30293,
        30549,
        30039,
        30295,
        30551,
    ]
    # energy counters (2x UINT64 = 8 registri)
    E_ADDRS = [801, 809]

    e_import = 0
    e_export = 0

    while True:
        # Tensioni (210..245 V circa)
        for a in VOLT_ADDRS:
            write_f32(hr, a, random.uniform(210.0, 245.0))

        # Potenze attive (W) e min/max
        for a in AP_ADDRS:
            write_f32(hr, a, random.uniform(-5000.0, 5000.0))

        # Potenze reattive (var)
        for a in RP_ADDRS:
            write_f32(hr, a, random.uniform(-3000.0, 3000.0))

        # Contatori energia (Wh) – 64 bit
        e_import += random.randint(50, 200)
        e_export += random.randint(0, 5)
        write_u64(hr, E_ADDRS[0], e_import)
        write_u64(hr, E_ADDRS[1], e_export)

        time.sleep(UPDATE_TIME)


if __name__ == "__main__":
    context, hr_block = create_context()

    # thread che aggiorna i registri ogni secondo
    t = threading.Thread(target=updater, args=(hr_block,), daemon=True)
    t.start()

    identity = ModbusDeviceIdentification()
    identity.VendorName = "ACME Automation"
    identity.ProductCode = "MODBUS"
    identity.VendorUrl = "https://example.com"
    identity.ProductName = "Mapped Modbus Server"
    identity.ModelName = "ModbusTCP-Mapped"
    identity.MajorMinorRevision = "1.1"

    print("Avvio server Modbus")
    StartTcpServer(context=context, identity=identity, address=("0.0.0.0", 502))
