# Simple EC2 Deployment Guide (Public IP Only — No Domain Needed)

Deploy and expose **ATSResume** directly on your **EC2 Public IP** (`http://<EC2_PUBLIC_IP>`) in 3 steps — no domain name, Route 53, or ALB required.

---

## Step 1 — Launch an Ubuntu EC2 Instance (AWS Console)
1. **AMI**: Ubuntu Server **24.04 LTS** (64-bit x86)
2. **Instance type**: `t3.small` (2 GB RAM) or `t3.medium` (4 GB RAM, faster build + OCR)
3. **Storage**: **20 GB gp3**
4. **Key pair**: Select or create a `.pem` key pair for SSH
5. **Auto-assign Public IP**: **Enable**
6. **Security Group (Inbound rules)**:
   - **SSH (`22`)** → **My IP**
   - **HTTP (`80`)** → **My IP** (recommended for private use) or **`0.0.0.0/0`** (for open public testing)

---

## Step 2 — SSH into EC2
```bash
chmod 400 your-key.pem
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>
```

---

## Step 3 — Clone & Start on Your Public IP
```bash
git clone https://github.com/satishreddy339/ATSResume.git
cd ATSResume
bash deploy/ec2/setup-ec2.sh
```

That's it! The script automatically:
1. Installs Docker & Docker Compose
2. Detects your **EC2 Public IP** (via IMDSv2)
3. Creates `.env` scoped to `http://<EC2_PUBLIC_IP>`
4. Builds the unified React SPA + FastAPI + Tesseract container and binds port **`80` → `8000`**
5. Verifies `/api/health` and prints your live links:
   - **Web App:** `http://<EC2_PUBLIC_IP>`
   - **API Docs:** `http://<EC2_PUBLIC_IP>/docs`
   - **Health Check:** `http://<EC2_PUBLIC_IP>/api/health`

*(Want port `8000` instead of `80`? Run `HOST_PORT=8000 bash deploy/ec2/setup-ec2.sh` and open TCP `8000` in your Security Group.)*

---

## Optional — Add Password Login on Public IP (Still No Domain)
To prevent strangers from opening `http://<EC2_PUBLIC_IP>`, put Caddy Basic Auth in front:

1. Bind Docker container to localhost only:
   ```bash
   sed -i 's|^HOST_BIND=.*|HOST_BIND=127.0.0.1|' .env
   sed -i 's|^HOST_PORT=.*|HOST_PORT=8000|' .env
   docker compose up -d
   ```
2. Install Caddy and configure [deploy/ec2/Caddyfile](../deploy/ec2/Caddyfile):
   ```bash
   sudo apt-get install -y caddy
   caddy hash-password --plaintext 'YOUR_STRONG_PASSWORD'
   # Paste the hash into deploy/ec2/Caddyfile, then:
   sudo cp deploy/ec2/Caddyfile /etc/caddy/Caddyfile
   sudo systemctl reload caddy
   ```
3. Keep visiting **`http://<EC2_PUBLIC_IP>`** — browsers now prompt for username `admin` and your password.

---

## Optional — Add Google Gemini API Key
```bash
nano .env                  # set GEMINI_API_KEY=your-key
docker compose up -d       # restarts with the key loaded into backend env
```

> **Important Security Note (IP-Only HTTP):** Publicly trusted HTTPS certificates normally require a domain name. Bare-IP HTTP (`http://<EC2_PUBLIC_IP>`) transmits data unencrypted — use it for **demos/sample data**, restrict the Security Group inbound rule to **My IP**, and avoid entering production API keys or sensitive personal resumes over open public HTTP.

---

## Redeploy Latest Updates (1 Command)
```bash
cd ATSResume && bash deploy/ec2/redeploy.sh
```
*(Preserves `.env` and your SQLite data volume, pulls the latest commit from GitHub, rebuilds with `--force-recreate`, checks `/api/health`, and prints your Public IP URL.)*

## Day-2 Commands
```bash
docker compose logs -f                    # live logs
docker compose ps                         # status
docker compose down                       # stop (keeps SQLite data)
docker compose down -v                    # stop & wipe all data
```

Remember to **stop or terminate** the EC2 instance when finished testing to avoid ongoing AWS charges.
