#!/bin/bash

set -euo pipefail

if [ ! "$(command -v vagrant)" ]; then
    echo "Vagrant not found, install it and try again."
    echo "https://developer.hashicorp.com/vagrant/downloads"
    exit 1
fi

if [ ! -f "./Vagrantfile" ] && [ ! -d "./vagrant-opnsense" ]; then
    echo "We are not in the correct folder! Run this script from the project root."
    exit 1
fi

if [ "$#" -ge 1 ]; then
    ACTION="$1"
else
    ACTION="up"
fi

if [ "$ACTION" == "provision" ]; then
    echo "Provisioning all VMs..."
    # Provision Edge and Private
    vagrant provision
    # Provision OPNsense
    cd vagrant-opnsense || exit 1
    vagrant provision
    cd ..
    exit 0
elif [ "$ACTION" == "destroy" ]; then
    echo "Destroying all VMs..."
    # Destroy Edge and Private
    vagrant destroy -f
    # Destroy OPNsense
    cd vagrant-opnsense || exit 1
    vagrant destroy -f
    cd ..
    exit 0
elif [ "$ACTION" == "halt" ]; then
    echo "Halting (stopping) all VMs..."
    # Halt Edge and Private
    vagrant halt
    # Halt OPNsense
    cd vagrant-opnsense || exit 1
    vagrant halt
    cd ..
    exit 0
elif [ "$ACTION" != "up" ]; then
cat <<EOF
╒═════════════════════════════════════════════════════════════════════╕
| Unrecognized option.                                                |
|                                                                     |
| Available options:                                                  |
| - up (Create and provision all VMs)                                 |
|   - If the VMs were previously stopped (halt), start them           |
| - provision (Provision created VMs: update their code and config)   |
| - destroy (Forcibly delete all VMs)                                 |
| - halt (Stop all VMs without deleting them)                         |
╘═════════════════════════════════════════════════════════════════════╛
EOF
exit 1
fi

cat <<EOF
╒═════════════════════════════════════════════════════════════════════╕
| Creation and provisioning of all VMs starts now.                    |
| We will create:                                                     |
| - OPNsense (NGFW)                                                   |
| - Edge (SDTs)                                                       |
| - Private (ADTs)                                                    |
|                                                                     |
| This operation can take a long time, expecially for OPNsense.       |
| Be patient and everything will be started up.                       |
╘═════════════════════════════════════════════════════════════════════╛

EOF

sleep 5

# Start OPNsense first, which takes the longest
cd vagrant-opnsense || exit 1

cat <<EOF
╒═════════════════════════════════════════════════════════════════════╕
| OPNsense VM creation and provisioning will start now.               |
| It will take some time.                                             |
| Just wait, the VM will be brought up with the provided              |
| configuration.                                                      |
╘═════════════════════════════════════════════════════════════════════╛

EOF

sleep 5

vagrant up

cat <<EOF
╒═════════════════════════════════════════════════════════════════════╕
| OPNsense VM created and provisioned successfully.                   |
|                                                                     |
| If you later want to destroy the virtual machine, run:              |
| vagrant destroy                                                     |
|                                                                     |
| from the vagrant-opnsense folder.                                   |
╘═════════════════════════════════════════════════════════════════════╛

EOF

cd ..

cat <<EOF
╒═════════════════════════════════════════════════════════════════════╕
| Now starting Edge and Private VMs.                                  |
|                                                                     |
| This shouldn't take too long.                                       |
╘═════════════════════════════════════════════════════════════════════╛

EOF

# Start Edge and Private VMs
vagrant up

cat <<EOF

╒═════════════════════════════════════════════════════════════════════╕
| All VMs created and provisioned successfully!                       |
|                                                                     |
| If you later want to destroy all virtual machines, run:             |
| ./start-all-vms destroy                                             |
|                                                                     |
| If you want to stop all VMs without deleting them, run:             |
| ./start-all-vms halt                                                |
|                                                                     |
| After stopping them, you can restart them by running:               |
| ./start-all-vms up                                                  |
╘═════════════════════════════════════════════════════════════════════╛
EOF
