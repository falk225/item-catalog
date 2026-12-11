#!/usr/bin/env bash
# One-time server setup; safe to re-run. Runs as root ON THE SERVER:
#   ssh <host> 'sudo bash -s' < deploy/server-setup.sh
# Creates the service user, directories, and /etc/item-catalog.env with a
# freshly generated signing key. Never prints the key.
set -euo pipefail

if ! dpkg -s python3-venv >/dev/null 2>&1; then
    echo "Installing python3-venv"
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q python3-venv >/dev/null
fi

if ! id itemcatalog >/dev/null 2>&1; then
    echo "Creating user itemcatalog"
    useradd --system --home-dir /var/lib/item-catalog --no-create-home \
        --shell /usr/sbin/nologin itemcatalog
fi

install -d -o itemcatalog -g itemcatalog -m 750 /var/lib/item-catalog
install -d -o root -g root -m 755 /opt/item-catalog

ENV_FILE=/etc/item-catalog.env
if [ ! -e "$ENV_FILE" ]; then
    echo "Creating $ENV_FILE (root, 600) with a new signing key"
    umask 077
    key=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    cat > "$ENV_FILE" <<EOF
SECRET_KEY=$key
DATABASE_URL=sqlite:////var/lib/item-catalog/catalog.db
TRUST_PROXY=1
DEMO_LOGIN_ENABLED=1
# Google sign-in: fill both in, then: sudo systemctl restart item-catalog
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
EOF
    unset key
    chown root:root "$ENV_FILE"
    chmod 600 "$ENV_FILE"
else
    echo "$ENV_FILE already exists; left unchanged"
fi
echo "Server setup done."
