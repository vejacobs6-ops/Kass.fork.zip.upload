#!/data/data/com.termux/files/usr/bin/bash
# KOMMANDRA AI - full edition on Android via Termux
# 1. Install Termux from F-Droid (https://f-droid.org/en/packages/com.termux/)
#    (the Play Store build is outdated - use F-Droid)
# 2. In Termux:  pkg install -y wget && wget -O - <raw-url-of-this-file> | bash
# 3. When done:  ./termux-run.sh   -> open http://127.0.0.1:8000 in your browser
set -e

echo "== Installing packages (few minutes) =="
pkg update -y
pkg install -y python clang cmake ninja git openssl libjpeg-turbo

echo "== Installing llama-cpp-python (compiles on-device, 5-20 min) =="
echo "   (skip with: SKIP_LLAMA=1 bash termux-setup.sh)"
if [ "${SKIP_LLAMA:-0}" != "1" ]; then
    MATHLIB=m pip install --no-cache-dir llama-cpp-python
fi

echo "== Fetching KOMMANDRA server =="
if [ ! -f server.py ]; then
    git clone --depth 1 --branch vibe/kommandra-ai-v2-e43910 \
        https://github.com/vejacobs6-ops/Kass.fork.zip.upload kommandra
    cd kommandra/python_ai_server
fi

echo "== Done =="
echo "Next:"
echo "  cd kommandra/python_ai_server"
echo "  KOMMANDRA_PASSWORD=choose-a-password python server.py"
echo "  -> open http://127.0.0.1:8000 in your phone browser"
echo ""
echo "Add a model: download any .gguf (Q4 recommended) in your browser,"
echo "then upload it in the dashboard's Models tab."
