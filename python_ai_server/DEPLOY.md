# Deploying KOMMANDRA AI (phone-friendly)

The server is a single container. Pick one of these routes — all doable from a
phone browser except the USB option, which needs any computer once.

## 1. Cloud: Render (easiest, free)

1. Go to [render.com](https://render.com), sign up / log in.
2. **New + → Blueprint**, connect your GitHub account, pick
   `vejacobs6-ops/Kass.fork.zip.upload`.
3. Render reads `python_ai_server/render.yaml`. When prompted, set the secret
   **KOMMANDRA_PASSWORD** — this is your dashboard login. Make it strong.
4. Deploy. Your URL: `https://kommandra-xxxx.onrender.com` (HTTPS automatic).
5. Open the URL, sign in with your password.

**Free-plan caveat:** the disk is ephemeral — memories reset on restart/redeploy.
Fine for dashboard/monitoring vibes; for persistent memory use option 2 or 3.

## 2. Cloud: Railway or Fly.io (persistent volume, still free-tier-able)

**Railway:** [railway.app](https://railway.app) → New Project → Deploy from
GitHub repo → set root directory to `python_ai_server` → add variable
`KOMMANDRA_PASSWORD` → add a Volume mounted at `/app/data` → Deploy.

**Fly.io:** needs the `flyctl` CLI (any computer or a GitHub Action):
```
fly launch --dockerfile python_ai_server/Dockerfile --env KOMMANDRA_PASSWORD=yourpassword
fly volumes create kommandra_data --size 1
fly deploy
```

## 3. Any computer or home server with Docker

```bash
cd python_ai_server
KOMMANDRA_PASSWORD=yourpassword docker compose up -d
# Dashboard: http://<machine-ip>:8000
```
Behind a reverse proxy (Caddy/Nginx) you get automatic HTTPS.

## 4. USB-stick portable image (any computer, no install)

On any machine with Docker (once):
```bash
docker build -t kommandra ./python_ai_server
docker save -o kommandra-usb.tar kommandra
# copy kommandra-usb.tar to the USB stick
```
On any other machine with Docker (no internet needed):
```bash
docker load -i /path/to/usb/kommandra-usb.tar
docker run -d -p 8000:8000 -e KOMMANDRA_PASSWORD=yourpassword \
  -v kommandra_data:/app/data -v kommandra_models:/app/models kommandra
```
Want GGUF inference baked in? Build with `--build-arg INSTALL_LLAMA=true`
(bigger image) and drop `.gguf` files into the mounted `models` volume.

## 5. Full edition ON your Android phone (Termux) — the 100% private option

Runs the complete server + real .gguf inference on-device. Nothing leaves the
phone. Needs ~1 GB free storage for the toolchain + model file sizes on top.

1. Install **Termux from F-Droid** (not the Play Store build):
   https://f-droid.org/en/packages/com.termux/
2. In Termux:
   ```bash
   pkg install -y wget
   wget -O termux-setup.sh <raw-url>/termux-setup.sh && bash termux-setup.sh
   ```
   (installs Python/clang/cmake, then compiles llama-cpp-python on-device,
   ~5–20 min on a modern phone)
3. Start it:
   ```bash
   cd kommandra/python_ai_server
   KOMMANDRA_PASSWORD=yourpassword python server.py
   ```
4. Open **http://127.0.0.1:8000** in your phone browser. Upload any `.gguf`
   (Q4 recommended) in the Models tab and hit Activate.

RAM sizing (Q4 quantized): model file size ≈ RAM needed + ~1–2 GB overhead.
- 12 GB phone: up to ~8B models (4–5 GB files) run well; 13B Q4 is tight
- Keep `n_ctx` modest (2048–4096) on phones; tune in Settings

Keep the screen-awake while a Termux session runs inference (Termux
notification → Acquire wakelock).

## Security model (what's built in)

- Password login required when `KOMMANDRA_PASSWORD` is set (PBKDF2-hashed at rest)
- HMAC-signed `HttpOnly` `SameSite=Strict` session cookies, 12h expiry
- Login rate-limiting: 5 wrong attempts → 15-minute lockout per IP
- CSRF header check (`X-Kommandra`) on all authenticated POSTs
- Security headers: `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, CSP
- Secrets never leave the machine: password stored only as a hash; export
  contains your data, never credentials
- Health endpoint `/api/health` stays public but returns only `{"status":"ok"}`
  when auth is on (for host uptime checks)

Change your password anytime: dashboard → Settings → **Set / change password**.
