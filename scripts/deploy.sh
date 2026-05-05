#!/bin/bash
set -e

# IntakeMarketSearch Automated Deployment Script for Debian 12 (Proxmox LXC)
# Run this script as root inside the LXC container.

echo "=========================================================="
echo " IntakeMarketSearch Automated Deployment Setup"
echo "=========================================================="

# 1. Ensure running as root
if [ "$EUID" -ne 0 ]; then
  echo "Please run as root (or use sudo)"
  exit 1
fi

# 2. Prompt for necessary variables
read -p "Enter your DuckDNS domain (e.g., myapp.duckdns.org): " DUCKDNS_DOMAIN
read -p "Enter your OpenAI API Key: " OPENAI_API_KEY
read -p "Enter your email address for Let's Encrypt SSL: " LETSENCRYPT_EMAIL

PROJECT_DIR="/opt/IntakeMarketSearch"
APP_USER="root" # Standard for dedicated LXCs, you can change this to a less privileged user if desired.

# 3. Install System Dependencies
echo "[1/6] Installing system dependencies..."
apt update && apt upgrade -y
apt install -y curl git python3 python3-venv python3-pip nginx certbot python3-certbot-nginx

# Install Node.js 20.x
if ! command -v node &> /dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
    apt install -y nodejs
fi

# 4. Backend Setup
echo "[2/6] Setting up Backend..."
cd $PROJECT_DIR/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
deactivate

# Create backend .env
cat <<EOF > $PROJECT_DIR/backend/.env
OPENAI_API_KEY="$OPENAI_API_KEY"
EOF

# Ensure data directories exist
mkdir -p $PROJECT_DIR/backend/data/uploads
mkdir -p $PROJECT_DIR/backend/data/reports

# 5. Frontend Setup
echo "[3/6] Setting up Frontend..."
cd $PROJECT_DIR/frontend
# Configure frontend to point to the correct public API URL (which will route through Nginx)
cat <<EOF > $PROJECT_DIR/frontend/.env.local
NEXT_PUBLIC_API_URL="https://$DUCKDNS_DOMAIN"
EOF

npm install
npm run build

# 6. Systemd Configuration
echo "[4/6] Configuring Systemd Services..."

# Backend Service
cat <<EOF > /etc/systemd/system/intake-backend.service
[Unit]
Description=IntakeMarketSearch Backend (FastAPI)
After=network.target

[Service]
User=$APP_USER
WorkingDirectory=$PROJECT_DIR/backend
Environment="PATH=$PROJECT_DIR/backend/venv/bin"
ExecStart=$PROJECT_DIR/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Frontend Service
cat <<EOF > /etc/systemd/system/intake-frontend.service
[Unit]
Description=IntakeMarketSearch Frontend (Next.js)
After=network.target

[Service]
User=$APP_USER
WorkingDirectory=$PROJECT_DIR/frontend
Environment="NODE_ENV=production"
Environment="PORT=3000"
ExecStart=/usr/bin/npm start
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable intake-backend
systemctl enable intake-frontend
systemctl start intake-backend
systemctl start intake-frontend

# 7. Nginx & SSL Configuration
echo "[5/6] Configuring Nginx and SSL..."

cat <<EOF > /etc/nginx/sites-available/intake
server {
    listen 80;
    server_name $DUCKDNS_DOMAIN;

    # Route /api to FastAPI backend
    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # Route everything else to Next.js frontend
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

# Enable the site and remove default
ln -sf /etc/nginx/sites-available/intake /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
systemctl restart nginx

# Obtain SSL Certificate
echo "[6/6] Generating SSL Certificate..."
certbot --nginx -d $DUCKDNS_DOMAIN --non-interactive --agree-tos -m $LETSENCRYPT_EMAIL

echo "=========================================================="
echo " Deployment Complete! 🚀"
echo " Access your application at: https://$DUCKDNS_DOMAIN"
echo "=========================================================="
