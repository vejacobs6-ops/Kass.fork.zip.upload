#!/data/data/com.termux/files/usr/bin/bash
# KOMMANDRA AI - run the full edition on Android (after termux-setup.sh)
cd "$(dirname "$0")" || exit 1
mkdir -p data models

# Fix llama-cpp-python on Termux: Python 3.13 on Android reports
# sys.platform == "android", which the loader doesn't recognise. Teach it.
SITE=$(python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])' 2>/dev/null)
LOADER="$SITE/llama_cpp/_ctypes_extensions.py"
if [ -f "$LOADER" ] && ! grep -q 'startswith("android")' "$LOADER"; then
    sed -i 's/sys\.platform\.startswith("linux")/sys.platform.startswith("linux") or sys.platform.startswith("android")/' "$LOADER" \
        && echo "Applied Termux/Android loader patch to llama_cpp."
fi

if [ -z "$KOMMANDRA_PASSWORD" ]; then
    echo "Tip: run with a password:  KOMMANDRA_PASSWORD=yours python server.py"
    echo "(not needed when staying on 127.0.0.1, but good hygiene)"
fi
exec python server.py "$@"
