# -*- mode: ruby -*-
# vi: set ft=ruby :

Vagrant.configure("2") do |config|
  #EDGE_BOX    = "generic/ubuntu2204"
  #PRIVATE_BOX = "generic/ubuntu2204"
  EDGE_BOX    = "ubuntu/jammy64"
  PRIVATE_BOX = "ubuntu/jammy64"

  EDGE_INT_IP = "192.168.60.10"
  EDGE_HOSTONLY_IP = "192.168.56.10"

  PRIVATE_INT_IP = "10.10.10.10"
  PRIVATE_HOSTONLY_IP = "192.168.56.11"

  EDGE_PROJECT_PATH = "/home/vagrant/projects/edge"
  PRIVATE_PROJECT_PATH = "/home/vagrant/projects/private"

  # ---------- EDGE ----------
  config.vm.define "edge" do |edgevm|
    edgevm.vm.box = EDGE_BOX
    edgevm.vm.hostname = "edge"

    # Scheda 1: NAT, impostata automaticamente da Vagrant

    # Scheda 2: rete interna per comunicazione Edge - Firewall
    edgevm.vm.network "private_network",
      virtualbox__intnet: "edgenetwork",
      ip: EDGE_INT_IP,
      :adapter => 2
    
    # Scheda 3: hostonly, per accedere noi all'interfaccia Web
    edgevm.vm.network "private_network",
      ip: EDGE_HOSTONLY_IP,
      :adapter => 3

    edgevm.vm.communicator = "ssh"
    edgevm.ssh.username = "vagrant"

    edgevm.vm.provider "virtualbox" do |vb|
      vb.name   = "edge"
      vb.cpus   = 2
      vb.memory = 2048

      # Apre la finestra della VM
      vb.gui = true
    end

    # Disabilita il mount automatico della cartella corrente
    edgevm.vm.synced_folder ".", "/vagrant", disabled: true

    edgevm.vm.provision "shell", inline: <<-SHELL
      if [ -d "#{EDGE_PROJECT_PATH}" ]; then
        echo "Removing existing project..."
        docker compose -f "#{EDGE_PROJECT_PATH}/docker-compose.yml" down --volumes || true
        rm -rf "#{EDGE_PROJECT_PATH}" || true
      fi
    SHELL

    # Carica il progetto nella VM
    edgevm.vm.provision "file", source: "./Single_Digital_Twin", destination: EDGE_PROJECT_PATH

    # Imposta la tastiera con layout italiano
    edgevm.vm.provision "shell", inline: <<-SHELL
      localectl set-locale "it_IT.UTF-8"

      # Non indentare!
      cat <<EOF > /etc/default/keyboard
#KEYBOARD CONFIGURATION FILE

#Consult the keyboard(5) manual page.

XKBMODEL="pc105"
XKBLAYOUT="it"
XKBVARIANT=""
XKBOPTIONS=""

BACKSPACE="guess"
EOF

      setupcon
    SHELL

    edgevm.vm.provision "shell", path: "scripts/install-docker.sh"

    # Route SDT responses through OPNsense
    edgevm.vm.provision "shell", inline: <<-SHELL
      ip route add #{PRIVATE_INT_IP}/32 via 192.168.60.123 dev enp0s8 || true
    SHELL

    # Abilita l'autenticazione SSH via password
    edgevm.vm.provision "shell", inline: <<-SHELL
      sed -i 's/^PasswordAuthentication .*/PasswordAuthentication yes/' /etc/ssh/sshd_config /etc/ssh/sshd_config.d/*
      systemctl restart sshd
    SHELL

    edgevm.vm.provision "shell", inline: <<-SHELL
      if [ -f "#{EDGE_PROJECT_PATH}/docker-compose.yml" ]; then
        docker compose -f "#{EDGE_PROJECT_PATH}/docker-compose.yml" up -d --build || true
      fi
    SHELL
  end

  # ---------- PRIVATE ----------
  config.vm.define "private" do |privatevm|
    privatevm.vm.box = PRIVATE_BOX
    privatevm.vm.hostname = "private"

    # Scheda 1: NAT, impostata automaticamente da Vagrant

    # Scheda 2: rete interna per comunicazione Private - Firewall
    privatevm.vm.network "private_network",
      virtualbox__intnet: "privatenetwork",
      ip: PRIVATE_INT_IP,
      :adapter => 2
    
    # Scheda 3: hostonly, per accedere noi all'interfaccia Web
    privatevm.vm.network "private_network",
      ip: PRIVATE_HOSTONLY_IP,
      :adapter => 3

    privatevm.vm.communicator = "ssh"
    privatevm.ssh.username = "vagrant"

    privatevm.vm.provider "virtualbox" do |vb|
      vb.name   = "private"
      vb.cpus   = 2
      vb.memory = 2048

      # Apre la finestra della VM
      vb.gui = true
    end

    # Disabilita il mount automatico della cartella corrente
    privatevm.vm.synced_folder ".", "/vagrant", disabled: true

    privatevm.vm.provision "shell", inline: <<-SHELL
      if [ -d "#{PRIVATE_PROJECT_PATH}" ]; then
        echo "Removing existing project..."
        docker compose -f "#{PRIVATE_PROJECT_PATH}/docker-compose.yml" down --volumes || true
        rm -rf "#{PRIVATE_PROJECT_PATH}" || true
      fi
    SHELL

    # Carica il progetto nella VM
    privatevm.vm.provision "file", source: "./Aggregated_DT", destination: PRIVATE_PROJECT_PATH

    # Imposta la tastiera con layout italiano
    privatevm.vm.provision "shell", inline: <<-SHELL
      localectl set-locale "it_IT.UTF-8"

      # Non indentare!
      cat <<EOF > /etc/default/keyboard
#KEYBOARD CONFIGURATION FILE

#Consult the keyboard(5) manual page.

XKBMODEL="pc105"
XKBLAYOUT="it"
XKBVARIANT=""
XKBOPTIONS=""

BACKSPACE="guess"
EOF

      setupcon
    SHELL

    privatevm.vm.provision "shell", path: "scripts/install-docker.sh"

    # Abilita l'autenticazione SSH via password
    privatevm.vm.provision "shell", inline: <<-SHELL
      sed -i 's/^PasswordAuthentication .*/PasswordAuthentication yes/' /etc/ssh/sshd_config /etc/ssh/sshd_config.d/*
      systemctl restart sshd
    SHELL

    privatevm.vm.provision "shell", inline: <<-SHELL
      if [ -f "#{PRIVATE_PROJECT_PATH}/docker-compose.yml" ]; then
        docker compose -f "#{PRIVATE_PROJECT_PATH}/docker-compose.yml" up -d --build || true
      fi
    SHELL
  end

end
