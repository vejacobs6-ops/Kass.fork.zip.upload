# KOMMANDRA AI — Phone Edition (Termux install)

This folder is the complete app. Nothing else is needed.

## One-time setup (in Termux)

Install Termux from **F-Droid** first (not Play Store):
https://f-droid.org/en/packages/com.termux/

Then in Termux:

```bash
pkg update -y
pkg install -y python clang cmake ninja unzip

# real .gguf inference (optional but recommended; compiles 5–20 min, one time)
MATHLIB=m pip install llama-cpp-python
```

## Getting this folder onto the phone

Option A — download in your phone browser, then in Termux:
```bash
termux-setup-storage          # tap "Allow"
cp ~/storage/downloads/kommandra-phone.zip ~
unzip kommandra-phone.zip
cd kommandra-phone
```

Option B — straight from the web inside Termux:
```bash
pkg install -y wget
wget https://github.com/vejacobs6-ops/Kass.fork.zip.upload/raw/vibe/kommandra-ai-v2-e43910/kommandra-phone.zip
unzip kommandra-phone.zip && cd kommandra-phone
```

## Run it

```bash
KOMMANDRA_PASSWORD=yourpassword bash termux-run.sh
```

Open **http://127.0.0.1:8000** in your phone browser.
First visit opens the Vibe Induction wizard.

## Add a model (real AI brain)

1. In your browser, download any `.gguf` model (Q4 quantized recommended;
   on a 12 GB phone, 7B–8B models with 4–5 GB files run well)
2. Dashboard → **Models** → upload the file → **Activate**
3. Chat. Your memories from past chats are injected into the model's context.

Without a model, the built-in learning brain (k-NN + Markov + feedback)
still works fully.

## Notes

- All data lives inside this folder (`data/`, `models/`, `settings.json`)
- Keep Termux's notification wakelock on while using it
  (Termux notification → Acquire wakelock)
- Stop the server with Ctrl+C in Termux (volume-down + C)
- Everything runs on-device; zero internet calls at runtime
