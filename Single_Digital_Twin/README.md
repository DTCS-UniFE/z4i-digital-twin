# Single Digital Twin (SDT)

Single Digital Twin of industrial machinery that collects the data through the native protocols (OPC UA, Modbus, MQTT) and exposes them via REST to the Aggregated Digital Twin (ADT).

Main services:

- **AD (SISMA)**: receives data via MQTT and exposes them as REST endpoints.
- **DMG**: reads OPC UA and Modbus data and exposes them as REST endpoints.
- **Servers with sample data**: OPC UA, Modbus TCP and MQTT (Mosquitto broker + publisher) that produce sample data.

## Project structure

- .env
- docker-compose.yml
- AD/
- DMG/
- server/
  - docker-compose.yml
  - opcua/
  - modbus/
  - mqtt/
  - mosquitto/

## Quickstart (Docker)

1. Configure the variables in [.env](.env) (see section "Variables .env").

2. Start all the SDT services (including the servers with sample data):

```bash
docker compose up
```

3. Logs:

```bash
docker compose logs --follow
```

4. Re-start of the project after changes:

```bash
docker compose up --build --force-recreate
```

5. Stop:

```bash
docker compose down
```

Ports exposed on the host:

- **DMG API HTTPS**: 5000, **Healthcheck HTTP**: 6000
- **AD API HTTPS**: 5001, **Healthcheck HTTP**: 6001
- **Mosquitto broker**: 1883 (compose network only, used internally)
- **Servers** OPC UA, Modbus and an MQTT publisher run in internal network of the compose and are reached by the SDT containers.

## Authentication (JWT)

Both AD and DMG require authentication to read the metrics that they expose through their REST API. The authentication is performed through the route /login. With the correct credentials AD and DMG generate a valid JWT. This will have to be added to the requests with the header "Authorization: Bearer <token>".

The credentials are defined in [.env](.env): `USERNAME`, `PASSWORD`

# Healthcheck

AD and DMG expose an endpoint to verify if they are running. To any request they reply with "OK". No authentication is needed and the endpoint is HTTP.

```bash
curl http://localhost:6000/   # DMG -> OK
curl http://localhost:6001/   # AD  -> OK
```

## Main endpoints

DMG ([DMG/flask_app.py](DMG/flask_app.py))

- Authentication: POST /login
- All the data: GET /all
- Specific data:
  - GET /api/get_status
  - GET /api/get_spindle
  - GET /api/get_axes
  - GET /api/get_alarm
  - GET /api/get_voltage
  - GET /api/get_active_power
  - GET /api/get_reactive_power
  - GET /api/get_total_energy

AD (SISMA) ([AD/flask_app.py](AD/flask_app.py))

- Authentication: POST /login
- All the data: GET /all
- Data by topic (examples): GET /IODIAG_ENV, /IODIAG_SENSORS, /IODIAG_AIR, /IODIAG_GAS, ... (see file for complete list)

Note: the test servers generate synthetic values:

- OPC UA server: [server/opcua/opcua_server.py](server/opcua/opcua_server.py) with policy Basic256Sha256_SignAndEncrypt and user "UaRead/UaRead".
- Modbus TCP server: [server/modbus/modbus_tcp_server.py](server/modbus/modbus_tcp_server.py)
- MQTT: Mosquitto broker + publisher [server/mqtt/mqtt_publisher.py](server/mqtt/mqtt_publisher.py)

## .env variables

File: [.env](.env)

| Variable              | Description                                              | Default                              |
| --------------------- | -------------------------------------------------------- | ------------------------------------ |
| `MQTT_BROKER_ADDRESS` | Hostname/IP of the MQTT broker for AD                    | `mosquitto` (docker-compose network) |
| `MQTT_BROKER_PORT`    | Port of the MQTT broker                                  | `1883`                               |
| `OPCUA_ADDRESS`       | OPC UA endpoint for DMG                                  | `opc.tcp://opcua-server:4840`        |
| `OPCUA_CLIENT_URI`    | OPC UA client application URI; if empty uses the default | `"urn:my-client-app:opcua:client1"`  |
| `MODBUS_HOST`         | Modbus TCP host for DMG                                  | `modbus-server`                      |
| `MODBUS_PORT`         | Modbus TCP port                                          | `502`                                |
| `USERNAME`            | User for `/login` on AD and DMG                          | `aggregated_dt`                      |
| `PASSWORD`            | Password for `/login`                                    | `adt_psw`                            |

These variables are propagated in the AD and DMG services through [docker-compose.yml](docker-compose.yml). The servers that generate test data use internal hostnames ("opcua-server", "modbus-server", "mosquitto").

## Data flow

- DMG:
  - OPC UA: [DMG/DT_interno_DMG.py](DMG/DT_interno_DMG.py) reads nodes and updates the state in background.
  - Modbus: [DMG/DT_interno_PAC3220.py](DMG/DT_interno_PAC3220.py) reads registers and updates the state.
  - REST: [DMG/flask_app.py](DMG/flask_app.py) exposes the endpoints (authentication necessary).
- AD (SISMA):
  - MQTT: [AD/twin_interno_SISMA.py](AD/twin_interno_SISMA.py) subscribes to the topics and maintains the current state.
  - REST: [AD/flask_app.py](AD/flask_app.py) exposes the endpoints (authentication necessary).

Both offer a simple HTTP healthcheck: [AD/healthcheck_app.py](AD/healthcheck_app.py), [DMG/healthcheck_app.py](DMG/healthcheck_app.py).

## Tests

Run local tests:

```bash
pip install -r tests/requirements.txt
pytest -q tests/test_endpoints.py
```

The tests verify the reachability and the presence of the expected keys in the responses: [tests/test_endpoints.py](tests/test_endpoints.py).

If you want to execute the tests automatically, uncomment the "tests" service in [docker-compose.yml](docker-compose.yml).

## Notes

- The REST endpoints use self-signed HTTPS ("adhoc"). The clients must disable the verification of the certificates (e.g. option `-k` of curl or parameter `verify=False` in Python requests).
