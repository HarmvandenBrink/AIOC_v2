#!/bin/sh
# Installs aioc-remote on Raspberry Pi OS (Bookworm or newer). Run as root:  sudo ./install.sh
set -eu
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
cd "$(dirname "$0")"
apt-get update
apt-get install -y python3 python3-aiohttp alsa-utils openssl
python3 -c 'import tomllib' || { echo "Python 3.11 or newer is required"; exit 1; }
id aioc >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin -G audio,plugdev aioc
install -d /opt/aioc-remote /etc/aioc-remote
rm -rf /opt/aioc-remote/aioc_remote
cp -r aioc_remote /opt/aioc-remote/
install -m 644 99-aioc.rules /etc/udev/rules.d/99-aioc.rules
udevadm control --reload && udevadm trigger || true
if [ ! -f /etc/aioc-remote/config.toml ]; then
    PW=$(openssl rand -base64 18)
    sed "s|CHANGE-ME|$PW|" config.example.toml > /etc/aioc-remote/config.toml
    echo "Generated web password: $PW   (stored in /etc/aioc-remote/config.toml)"
fi
if [ ! -f /etc/aioc-remote/cert.pem ]; then
    openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=$(hostname)" \
        -keyout /etc/aioc-remote/key.pem -out /etc/aioc-remote/cert.pem 2>/dev/null
fi
chown -R root:aioc /etc/aioc-remote; chmod 750 /etc/aioc-remote; chmod 640 /etc/aioc-remote/*
install -m 644 aioc-remote.service /etc/systemd/system/aioc-remote.service
printf '#!/bin/sh\ncd /opt/aioc-remote && exec python3 -m aioc_remote.cli "$@"\n' > /usr/local/bin/aiocctl; chmod 755 /usr/local/bin/aiocctl
systemctl daemon-reload
systemctl enable --now aioc-remote
echo "Done. Open https://$(hostname -I | awk '{print $1}'):8073/ (accept the self-signed certificate once)."
