#!/usr/bin/env bash
# Deploy the committed HEAD to the server. Run from a dev machine:
#   deploy/deploy.sh [ssh-host]        (default host alias: falkenstine-tech)
# Needs deploy/server-setup.sh to have run once on the server.
set -euo pipefail
HOST=${1:-falkenstine-tech}
VHOST=/etc/nginx/sites-available/evanfalkenstine.net

cd "$(git rev-parse --show-toplevel)"
if [ -n "$(git status --porcelain)" ]; then
    echo "Uncommitted changes; commit first so the server runs a known revision." >&2
    exit 1
fi
rev=$(git rev-parse --short HEAD)
echo "Deploying $rev to $HOST"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git archive --format=tar --prefix=src/ HEAD > "$tmp/app.tar"
# Exact versions with hashes from uv.lock; pip refuses anything that doesn't match.
uv export --frozen --no-dev --no-emit-project --quiet -o "$tmp/requirements.txt"
echo "$rev" > "$tmp/REVISION"
tar -rf "$tmp/app.tar" -C "$tmp" --transform 's,^,src/,' requirements.txt REVISION

ssh "$HOST" "sudo rm -rf /opt/item-catalog/src.new && sudo mkdir -p /opt/item-catalog/src.new \
    && sudo tar -x -C /opt/item-catalog/src.new --strip-components=1" < "$tmp/app.tar"

ssh "$HOST" "sudo VHOST=$VHOST bash -s" <<'REMOTE'
set -euo pipefail
cd /opt/item-catalog
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip install -q --disable-pip-version-check --require-hashes -r src.new/requirements.txt
venv/bin/pip install -q --disable-pip-version-check --no-deps --force-reinstall ./src.new
rm -rf src.prev
if [ -d src ]; then mv src src.prev; fi
mv src.new src

install -m 644 src/deploy/item-catalog.service src/deploy/item-catalog-prune.service \
    src/deploy/item-catalog-prune.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q item-catalog item-catalog-prune.timer
systemctl restart item-catalog
systemctl start item-catalog-prune.timer

for _ in $(seq 1 20); do
    curl -fsS -o /dev/null http://127.0.0.1:8001/healthz && break
    sleep 0.5
done
curl -fsS http://127.0.0.1:8001/healthz >/dev/null || {
    echo "App did not become healthy:" >&2
    journalctl -u item-catalog -n 40 --no-pager >&2
    exit 1
}
echo "App healthy on 127.0.0.1:8001 (revision $(cat src/REVISION))"

install -m 644 src/deploy/nginx-location.conf /etc/nginx/snippets/item-catalog.conf
if ! grep -q 'snippets/item-catalog.conf' "$VHOST"; then
    cp -p "$VHOST" "$VHOST.bak-item-catalog"
    # One include line in the 443 server block, right after its error_page line.
    sed -i '0,/^\s*error_page 404 \/404.html;/s//&\n\n    include snippets\/item-catalog.conf;/' "$VHOST"
    grep -q 'snippets/item-catalog.conf' "$VHOST" || {
        echo "Could not place the include line in $VHOST" >&2
        exit 1
    }
fi
if nginx -t -q; then
    systemctl reload nginx
    echo "nginx reloaded"
else
    if [ -e "$VHOST.bak-item-catalog" ]; then
        cp -p "$VHOST.bak-item-catalog" "$VHOST"
        echo "nginx -t failed; restored $VHOST" >&2
    fi
    exit 1
fi
REMOTE
echo "Deployed $rev"
