#!/usr/bin/env bash
set -euo pipefail

need() { command -v "$1" >/dev/null || { echo "Missing $1"; exit 1; }; }
need VBoxManage

create_if() {
  local ifname="$1" ip="$2" mask="$3"
  if ! VBoxManage list hostonlyifs | grep -q "^Name: *$ifname$"; then
    echo "Creating $ifname ..."
    VBoxManage hostonlyif create
  fi
  echo "Configuring $ifname ..."
  VBoxManage hostonlyif ipconfig "$ifname" --ip "$ip" --netmask "$mask"
}

create_if "vboxnet0" "192.168.56.1" "255.255.255.0"

echo "Host-only ready:"
VBoxManage list hostonlyifs | awk '/^Name:|IPAddress:/{print}'
