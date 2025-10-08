# Aggregated Digital Twin (ADT)

Web application and APIs that aggregate data exposed by the Single Digital Twins (DMG and SISMA) and provide visualization, user authentication, and secure access/firewall management features.

- **Backend**: Flask + SQLite (instance/users.db), integration with SDTs via HTTPS requests (with JWT for authentication).
- **Frontend**: Jinja2 templates (templates) and static assets (static).

## Project structure

- .env
- docker-compose.yml
- app/
  - Dockerfile
  - requirements.txt
  - run.py
  - \_\_init\_\_.py
  - config.py
  - adt/
  - decorators/
  - instance/
  - models/
  - routes/
  - services/
  - static/
  - templates/
  - utility/

## Quickstart (Docker)

1. Configure the variables in .env (see section ".env variables").
2. Start the services:

```bash
docker compose up
```

The web interface will be available at http://192.168.56.11:8080 (IP defined in the Vagrantfile, port defined in the docker-compose).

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

**TLS Note**: if the Single Digital Twins use self-signed HTTPS certificates, enable the variable to disable certificate verification (see VERIFY_TLS below).

## Backend

- **Framework**: Flask ([app/\_\_init\_\_.py](app/__init__.py), [app/run.py](app/run.py)).
- **Configuration**: [app/config.py](app/config.py) reads environment variables ([.env](.env)).
- **Persistence**: SQLite ([app/instance/users.db](app/instance/users.db)) for users of the web application.
- **SDT integration**:
  - [app/adt/ADT_DMG.py](app/adt/ADT_DMG.py): integration with DMG SDT (reads from JWT-protected REST endpoints).
  - [app/adt/ADT_sisma.py](app/adt/ADT_sisma.py): integration with SISMA/AD SDT (reads from JWT-protected REST endpoints).
  - [app/adt/common.py](app/adt/common.py): common functions (auth towards SDTs, requests, parsing).
- **Services**:
  - [app/services/firewall_manager.py](app/services/firewall_manager.py): management of firewall rules/policies.
  - [app/services/secure_access_manager.py](app/services/secure_access_manager.py): management of secure access/ZTA.
  - [app/services/stats_manager.py](app/services/stats_manager.py): collection of statistics related to the SDTs.
  - [app/services/traffic_manager.py](app/services/traffic_manager.py): traffic control (opening/closing).
- **Main routes** (see files in [app/routes/](app/routes/) for all routes):
  - [app/routes/auth.py](app/routes/auth.py): login, logout, registration.
  - [app/routes/dt_data.py](app/routes/dt_data.py): aggregation and proxy of data from DMG/AD.
  - [app/routes/api.py](app/routes/api.py), [app/routes/status.py](app/routes/status.py): API/health and app status.
  - [app/routes/firewall.py](app/routes/firewall.py), [app/routes/traffic.py](app/routes/traffic.py): firewall, secure access and traffic management.
- **Middleware/decorators**:
  - [app/decorators/require_login.py](app/decorators/require_login.py): page protection.
  - [app/decorators/jinja_extensions.py](app/decorators/jinja_extensions.py): helpers for templates.

## Frontend

- **templates/**: Jinja2 pages (base.html, index.html, login.html, ...).
- **static/**: JS/CSS for UI, dashboard, charts and firewall/traffic controls.
- **Jinja extensions**: [app/decorators/jinja_extensions.py](app/decorators/jinja_extensions.py).

## .env variables

File: [.env](.env). Check [app/config.py](app/config.py) for further details and the defaults applied at runtime.

| Variable                    | Description                                                                                        | Example/Default                   |
| --------------------------- | -------------------------------------------------------------------------------------------------- | --------------------------------- |
| `FLASK_HOST`                | Bind host of the web application                                                                   | 0.0.0.0                           |
| `FLASK_PORT`                | HTTP port exposed by the app (in the container)                                                    | 5000 (mapped to 8080 on the host) |
| `FLASK_DEBUG`               | Flask mode                                                                                         | false                             |
| `LOG_LEVEL`                 | Log level                                                                                          | INFO                              |
| `DATABASE_URL`              | Users DB URL (SQLAlchemy/SQLite)                                                                   | sqlite:///users.db                |
| `FIREWALL_API_URL`          | Base URL of the firewall Web GUI/API (OPT2 interface)                                              | https://10.10.10.123              |
| `FIREWALL_API_KEY`          | API Key for authentication to the firewall                                                         | <api_key>                         |
| `FIREWALL_API_SECRET`       | API Secret for authentication to the firewall                                                      | <api_secret>                      |
| `FIREWALL_VERIFY_SSL`       | SSL certificate verification of the firewall                                                       | false/true                        |
| `SISMA_RULE_UUID`           | UUID of the firewall rule for traffic towards SISMA SDT                                            | b37bc96e-...                      |
| `DMG_RULE_UUID`             | UUID of the firewall rule for traffic towards DMG SDT                                              | 33ee5c7d-...                      |
| `DT_SISMA_HOST`             | Host/IP of the SISMA SDT reached via firewall                                                      | 10.10.10.123                      |
| `DT_SISMA_PORT`             | API port of the SISMA SDT                                                                          | 5001                              |
| `DT_SISMA_HEALTHCHECK_PORT` | Healthcheck port of the SISMA SDT                                                                  | 6001                              |
| `DT_DMG_HOST`               | Host/IP of the DMG SDT reached via firewall                                                        | 10.10.10.123                      |
| `DT_DMG_PORT`               | API port of the DMG SDT                                                                            | 5000                              |
| `DT_DMG_HEALTHCHECK_PORT`   | Healthcheck port of the DMG SDT                                                                    | 6000                              |
| `DT_1_NAME`                 | Display name for SDT 1                                                                             | SISMA                             |
| `DT_2_NAME`                 | Display name for SDT 2                                                                             | DMG                               |
| `DTS_VERIFY_SSL`            | SSL certificates verification towards the SDTs (false for self-signed)                             | false/true                        |
| `ADT_OPEN_PORTS_JIT`        | Just-In-Time firewall port opening for each request towards the SDTs                               | false/true                        |
| `PORTS_ARE_OPEN_ON_STARTUP` | Initial state of the firewall ports at startup (optional; default: opposite of ADT_OPEN_PORTS_JIT) | false/true                        |
| `USERNAME`                  | Username to authenticate to the SDTs (endpoint /login)                                             | aggregated_dt                     |
| `PASSWORD`                  | Password to authenticate to the SDTs                                                               | adt_psw                           |

## Notes

- With VERIFY_TLS=false, requests to the SDTs accept self-signed certificates (use in test environments).
