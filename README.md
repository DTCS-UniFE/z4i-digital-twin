# Z4I - Digital Twin ZTA

Demonstration platform for industrial Digital Twins with:

- **Single Digital Twin (SDT)** for machines/plants (OPC UA, Modbus, MQTT) exposed via REST with authentication by means of JWT.
- **Aggregated Digital Twin (ADT)** web app that aggregates and displays the data of the SDTs and integrates secure access management via **OPNsense firewall (NGFW)**.
- Virtualized laboratory environment with Vagrant + VirtualBox: Edge (SDT), Private (ADT), OPNsense (NGFW).

Main components:

- **Single_Digital_Twin/** - SDT DMG and SISMA services, plus servers with sample data.
- **Aggregated_DT/** - Flask backend and Jinja2 frontend for aggregation, dashboard and firewall integration.
- **vagrant-opnsense/** - Preconfigured OPNsense VM (API, static/NAT/automation rules).
- **Vagrantfile** - Defines the "edge" (SDT) and "private" (ADT) VMs.
- **start-all-vms.sh** - Single script to create/manage all the VMs.
- **scripts/** - Utilities to prepare the environment (Docker in the VMs, host-only networks, etc.).

Specific README links:

- SDT: [Single_Digital_Twin/README.md](Single_Digital_Twin/README.md)
- ADT: [Aggregated_DT/README.md](Aggregated_DT/README.md)

## Architecture and topology

![Project Architecture](images/project-architecture.png)

- Edge VM
  - Hosts the SDT containers (DMG and SISMA) and the servers with sample data (OPC UA, Modbus, MQTT).
  - Interfaces:
    - edgenetwork: 192.168.60.10 (towards OPNsense 192.168.60.123)
    - host-only: 192.168.56.10 (access from the host machine)
- Private VM
  - Hosts the ADT containers (web + API).
  - Interfaces:
    - privatenetwork: 10.10.10.10 (towards OPNsense 10.10.10.123)
    - host-only: 192.168.56.11 (access from the host machine)
- OPNsense VM
  - Routes/controls the traffic between Edge and Private, exposes APIs for JIT openings of the ports towards SDT.
  - Web Interface: 192.168.56.123 (access from the host machine)

The SDT services expose HTTPS APIs (self-signed) and an endpoint for healthcheck (HTTP); ADT performs login with JWT towards SDT and can open/close ports on the OPNsense firewall via API.

## Repository structure

- **Aggregated_DT/**
  - app/ (Flask backend, services, templates, static)
  - .env, docker-compose.yml, README.md
- **Single_Digital_Twin/**
  - AD/, DMG/, server/ (OPC UA, Modbus, MQTT), tests/
  - .env, docker-compose.yml, README.md
- **vagrant-opnsense/**
  - Dedicated Vagrantfile and XML files of OPNsense configuration
- **Vagrantfile (root)** - defines edge (SDT) and private (ADT) VMs
- **start-all-vms.sh** - management of all the VMs (edge, private, opnsense)
- **scripts/**
  - install-docker.sh - installs Docker in the VMs
  - setup-vboxnets.sh - prepares the host-only networks of VirtualBox (optional)

## Prerequisites

On the host computer (Linux):

- VirtualBox
- Vagrant
- 8 GB free RAM recommended
- If necessary, prepare the host-only networks of VirtualBox with [scripts/setup-vboxnets.sh](scripts/setup-vboxnets.sh)

## Quick start with Vagrant

1. From the root of the project:

```bash
./start-all-vms.sh up
```

The script:

- Starts and provisions OPNsense (it can take a few minutes).
- Starts Edge (SDT) and Private (ADT), installs Docker and launches the composes.

2. Web access

- ADT UI: http://192.168.56.11:8080 (host-only IP "private", port defined in the docker-compose of Aggregated_DT)
- SDT API (via firewall for ADT):
  - https://192.168.56.10:5000 (DMG)
  - https://192.168.56.10:5001 (SISMA)
- SDT healthcheck:
  - DMG: http://192.168.56.10:6000
  - SISMA: http://192.168.56.10:6001

3. Logs and management

```bash
# Logs of the "private" VM
vagrant ssh private
cd /home/vagrant/projects/private
docker compose logs --follow

# Logs of the "edge" VM
vagrant ssh edge
cd /home/vagrant/projects/edge
docker compose logs --follow
```

4. Stop/management of VMs

```bash
./start-all-vms.sh halt      # Stop
./start-all-vms.sh destroy   # Delete all the VMs
./start-all-vms.sh provision # Reprovision configurations (useful during development)
```

References:

- Script: [start-all-vms.sh](start-all-vms.sh)
- Vagrantfile: [Vagrantfile](Vagrantfile)
- OPNsense: [vagrant-opnsense/](vagrant-opnsense/)

## Components

### Single Digital Twin (SDT)

- Data collection:
  - DMG: OPC UA + Modbus TCP
  - SISMA (AD): MQTT
- Exposure of REST APIs with authentication with JWT: /login to obtain token; data endpoints protected.
- HTTP healthcheck without auth (port 6000 DMG, 6001 SISMA).
- Detailed README: [Single_Digital_Twin/README.md](Single_Digital_Twin/README.md)

### Aggregated Digital Twin (ADT)

- Web application for visualization of SDT data and control of the firewall.
- Flask backend + SQLite; SDT integration via HTTPS/JWT.
- Jinja2 frontend (templates) + static CSS and JS (static).
- OPNsense firewall integration for _secure access_ and Just-In-Time opening of ports.
- Detailed README: [Aggregated_DT/README.md](Aggregated_DT/README.md)

## Flows and security

- SDT authentication:

  - Obtain token: POST /login with JSON `{"username": "...", "password": "..."}`

- Use header `Authorization: Bearer <token>` for subsequent calls.
- Certificates:
  - SDTs expose self-signed HTTPS ("adhoc"); set DTS_VERIFY_SSL=false in ADT for test environment, or configure trust of the certificates.
- Firewall:
  - ADT can dynamically open/close the ports towards the SDTs (ADT_OPEN_PORTS_JIT=true) via OPNsense API.
  - Rules identified by UUID (SISMA_RULE_UUID, DMG_RULE_UUID).

## Screenshots

ADT Dashboard

![Dashboard](images/dashboard.png)

Traffic stats and management dashboard

![Traffic](images/traffic.png)
