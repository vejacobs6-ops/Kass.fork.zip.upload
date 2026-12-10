#!/data/data/com.termux/files/usr/bin/bash
# KOMMANDRA AI - run the full edition on Android (after termux-setup.sh)
cd "$(dirname "$0")" || exit 1
mkdir -p data models
if [ -z "$KOMMANDRA_PASSWORD" ]; then
    echo "Tip: run with a password:  KOMMANDRA_PASSWORD=yours python server.py"
    echo "(not needed when staying on 127.0.0.1, but good hygiene)"
fi
exec python server.py "$@"
