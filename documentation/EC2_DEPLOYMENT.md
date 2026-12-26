# Simple EC2 Deployment Guide — ATSResume Web App

The fastest way to run **ATSResume** publicly on AWS EC2 using the included `Dockerfile`, `docker-compose.yml`, and `deploy/ec2/setup-ec2.sh`.

---

## Step 1 — Launch an EC2 Instance (AWS Console)
1. **AMI**: Ubuntu Server **24.04 LTS** (64-bit x86)
2. **Instance type**: `t3.small` (recommended, 2 GB RAM) or `t3.medium` (4 GB RAM for fast builds & OCR)
3. **Storage**: **20 GB gp3**
4. **Key pair**: Select or create an `.pem` key pair for SSH
5. **Network / Auto-assign Public IP**: **Enable**
6. **Security Group (Inbound rules)**:
   - **SSH (`22`)** → **My IP** (never `0.0.0.0/0` in production)
   - **Custom TCP (`8000`)** → **My IP** (or `0.0.0.0/0` for temporary public testing)
   - *(Optional for HTTPS with a domain)* **HTTP (`80`)** and **HTTPS (`443`)** → `0.0.0.0/0`

---

## Step 2 — SSH into your EC2 instance
```bash
chmod 400 your-key.pem
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>
```

---

## Step 3 — Clone & Start in 2 Commands
```bash
git clone https://github.com/satishreddy339/ATSResume.git
cd ATSResume
bash deploy/ec2/setup-ec2.sh
```

What `setup-ec2.sh` does automatically:
1. Installs Docker & Docker Compose plugin (if not installed)
2. Creates `.env` from `.env.example` (keeps existing `.env` untouched)
3. Builds the unified container (React SPA + FastAPI + Tesseract OCR) and starts it with persistent SQLite volume (`atsresume_data`)
4. Waits for `/api/health` and prints your live **Public IP URL**:
   - **Web App:** `http://<EC2_PUBLIC_IP>:8000`
   - **API Docs:** `http://<EC2_PUBLIC_IP>:8000/docs`
   - **Health:** `http://<EC2_PUBLIC_IP>:8000/api/health`

*(Optional)* Add your Gemini API key afterward:
```bash
nano .env                  # set GEMINI_API_KEY=your-key
docker compose up -d       # restart container with updated env
```

---

## Step 4 — Enable Automatic HTTPS + Login (Recommended Before Real Resumes)
> **Warning:** Plain HTTP (`http://<IP>:8000`) sends resumes and API keys unencrypted and has no login screen. For real use, add a domain and **Caddy** (automatic Let's Encrypt TLS + Basic Auth):

1. Point a DNS **A record** (e.g., `ats.yourdomain.com`) to `<EC2_PUBLIC_IP>`.
2. Bind ATSResume to localhost only in `.env`:
   ```bash
   echo "HOST_BIND=127.0.0.1" >> .env
   sed -i 's|^CORS_ORIGINS=.*|CORS_ORIGINS=https://ats.yourdomain.com|' .env
   docker compose up -d
   ```
3. Generate a password hash & start Caddy:
   ```bash
   sudo apt-get install -y caddy
   caddy hash-password --plaintext 'YOUR_STRONG_PASSWORD'
   # Edit deploy/ec2/Caddyfile with your domain + hash, then:
   sudo cp deploy/ec2/Caddyfile /etc/caddy/Caddyfile
   sudo systemctl reload caddy
   ```
4. Remove inbound port `8000` from your EC2 Security Group (keep only `22` My IP, `80`, `443`).
5. Access securely at **`https://ats.yourdomain.com`**!

---

## Useful Day-2 Commands
```bash
# View live logs
docker compose logs -f

# Update to latest code from GitHub
git pull && docker compose up -d --build

# Check health & running containers
docker compose ps
curl -s http://127.0.0.1:8000/api/health

# Stop & restart
docker compose stop
docker compose start

# Stop & remove container (keeps SQLite data volume)
docker compose down

# Complete wipe (removes SQLite data volume too)
docker compose down -v
```

Remember to **stop or terminate** the EC2 instance when finished testing to avoid ongoing AWS charges.
