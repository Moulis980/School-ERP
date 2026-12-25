# School ERP Deployment Guide

Use [Campus setup and acceptance](CAMPUS.md) for the current Vue output directory, site migration, controller checks and role tests.

## Overview

This guide covers production deployment of the School ERP application on a Frappe Bench environment.

## Prerequisites

### Server Requirements
| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 4 vCPU | 8 vCPU |
| RAM | 16 GB | 32 GB |
| Storage | 100 GB SSD | 200 GB SSD |
| OS | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS |

### Software Requirements
- Python 3.14+
- Node.js 20+ (for frontend build)
- MariaDB 10.6+
- Redis 7+
- Nginx
- Supervisor
- Git

### Frappe Bench
- Frappe Framework 16.56.0+
- ERPNext 16.62.0+
- Custom `school` app

## Architecture

```
Internet → Nginx (SSL) → Frappe (Gunicorn) → MariaDB
                    ↘ Redis (Cache/Queue)
                    ↘ Supervisor (Worker/Scheduler)
```

## Installation Steps

### 1. Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3.14 python3.14-venv python3.14-dev \
    mariadb-server mariadb-client redis-server nginx supervisor \
    git curl wget build-essential libssl-dev libffi-dev \
    python3.14-distutils software-properties-common

# Install Node.js 20
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# Verify versions
python3.14 --version  # 3.14.x
node --version        # v20.x.x
npm --version         # 10.x.x
mariadb --version     # 10.6+
redis-server --version # 7.x
```

### 2. MariaDB Configuration

```bash
sudo mysql_secure_installation

# Configure for Frappe
sudo tee /etc/mysql/mariadb.conf.d/99-frappe.cnf > /dev/null <<'EOF'
[mysqld]
character-set-client-handshake = FALSE
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
bind-address = 127.0.0.1
innodb_file_format = Barracuda
innodb_file_per_table = 1
innodb_large_prefix = 1
innodb_buffer_pool_size = 4G
max_connections = 500
EOF

sudo systemctl restart mariadb
```

### 3. Redis Configuration

```bash
sudo tee /etc/redis/redis.conf > /dev/null <<'EOF'
bind 127.0.0.1
port 6379
requirepass YOUR_STRONG_REDIS_PASSWORD
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
EOF

sudo systemctl restart redis
```

### 4. Frappe User & Bench Setup

```bash
# Create frappe user
sudo useradd -m -s /bin/bash frappe
sudo usermod -aG sudo frappe

# Switch to frappe user
sudo su - frappe

# Install bench
pip3.14 install --user frappe-bench

# Initialize bench
cd /home/frappe
bench init frappe3-bench --frappe-branch version-16 --python python3.14
cd frappe3-bench

# Configure common site config
bench set-config -g db_host 127.0.0.1
bench set-config -g redis_cache redis://:YOUR_STRONG_REDIS_PASSWORD@127.0.0.1:6379/1
bench set-config -g redis_queue redis://:YOUR_STRONG_REDIS_PASSWORD@127.0.0.1:6379/2
bench set-config -g redis_socketio redis://:YOUR_STRONG_REDIS_PASSWORD@127.0.0.1:6379/3
bench set-config -g developer_mode 0
bench set-config -g force_https 1
```

### 5. Get School App

```bash
cd /home/frappe/frappe3-bench/apps
git clone https://github.com/your-org/school.git
cd school
git checkout main  # or specific release tag
```

### 6. Create Site & Install Apps

```bash
cd /home/frappe/frappe3-bench

# Create site
bench new-site schoolerp.local \
    --mariadb-root-username root \
    --mariadb-root-password MYSQL_ROOT_PASSWORD \
    --admin-password ADMIN_PASSWORD \
    --install-app erpnext \
    --install-app school

# Enable scheduler
bench --site schoolerp.local enable-scheduler

# Set as default site
bench use schoolerp.local
```

### 7. Build Frontend Assets

```bash
cd /home/frappe/frappe3-bench/apps/school/frontend

# Install dependencies
npm ci

# Build for production
npm run build

# Collect assets in Frappe
cd /home/frappe/frappe3-bench
bench build --app school
bench --site schoolerp.local clear-cache
bench --site schoolerp.local clear-website-cache
```

### 8. Nginx Configuration

```bash
sudo tee /etc/nginx/sites-available/schoolerp.local > /dev/null <<'EOF'
upstream frappe {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name schoolerp.local;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name schoolerp.local;

    ssl_certificate /etc/letsencrypt/live/schoolerp.local/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/schoolerp.local/privkey.pem;
    
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    
    client_max_body_size 50M;
    
    root /home/frappe/frappe3-bench/sites;
    
    # Frappe static files
    location /assets {
        alias /home/frappe/frappe3-bench/sites/assets;
        expires 1y;
        add_header Cache-Control "public, immutable";
        try_files $uri $uri/ =404;
    }
    
    # School app static files
    location /assets/school {
        alias /home/frappe/frappe3-bench/apps/school/public;
        expires 1y;
        add_header Cache-Control "public, immutable";
        try_files $uri $uri/ =404;
    }
    
    # School SPA frontend
    location /school {
        try_files $uri $uri/ /school/index.html;
        
        # SPA fallback for client-side routing
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
    
    # Frappe API and Desk
    location / {
        proxy_pass http://frappe;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
        
        # WebSocket support for Realtime
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    # Block access to sensitive files
    location ~ /\. {
        deny all;
    }
    
    location ~* \.(sql|dump|bak)$ {
        deny all;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/schoolerp.local /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 9. SSL Certificate (Let's Encrypt)

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d schoolerp.local --non-interactive --agree-tos -m admin@schoolerp.local
```

### 10. Supervisor Configuration

```bash
sudo tee /etc/supervisor/conf.d/frappe.conf > /dev/null <<'EOF'
[program:frappe-web]
command=/home/frappe/frappe3-bench/env/bin/gunicorn -b 127.0.0.1:8000 -w 4 -t 120 frappe.app:application
directory=/home/frappe/frappe3-bench/sites
user=frappe
autostart=true
autorestart=true
stdout_logfile=/home/frappe/frappe3-bench/logs/web.out.log
stderr_logfile=/home/frappe/frappe3-bench/logs/web.err.log
environment=PATH="/home/frappe/frappe3-bench/env/bin:%(ENV_PATH)s"

[program:frappe-worker-short]
command=/home/frappe/frappe3-bench/env/bin/python -m frappe.utils.background_jobs worker -q short
directory=/home/frappe/frappe3-bench/sites
user=frappe
autostart=true
autorestart=true
numprocs=2
stdout_logfile=/home/frappe/frappe3-bench/logs/worker_short.out.log
stderr_logfile=/home/frappe/frappe3-bench/logs/worker_short.err.log

[program:frappe-worker-long]
command=/home/frappe/frappe3-bench/env/bin/python -m frappe.utils.background_jobs worker -q long
directory=/home/frappe/frappe3-bench/sites
user=frappe
autostart=true
autorestart=true
numprocs=2
stdout_logfile=/home/frappe/frappe3-bench/logs/worker_long.out.log
stderr_logfile=/home/frappe/frappe3-bench/logs/worker_long.err.log

[program:frappe-worker-default]
command=/home/frappe/frappe3-bench/env/bin/python -m frappe.utils.background_jobs worker -q default
directory=/home/frappe/frappe3-bench/sites
user=frappe
autostart=true
autorestart=true
numprocs=2
stdout_logfile=/home/frappe/frappe3-bench/logs/worker_default.out.log
stderr_logfile=/home/frappe/frappe3-bench/logs/worker_default.err.log

[program:frappe-scheduler]
command=/home/frappe/frappe3-bench/env/bin/python -m frappe.utils.scheduler
directory=/home/frappe/frappe3-bench/sites
user=frappe
autostart=true
autorestart=true
stdout_logfile=/home/frappe/frappe3-bench/logs/scheduler.out.log
stderr_logfile=/home/frappe/frappe3-bench/logs/scheduler.err.log

[program:frappe-socketio]
command=/home/frappe/frappe3-bench/env/bin/node /home/frappe/frappe3-bench/apps/frappe/socketio.js
directory=/home/frappe/frappe3-bench
user=frappe
autostart=true
autorestart=true
stdout_logfile=/home/frappe/frappe3-bench/logs/socketio.out.log
stderr_logfile=/home/frappe/frappe3-bench/logs/socketio.err.log
EOF

sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl status
```

### 11. Log Rotation

```bash
sudo tee /etc/logrotate.d/frappe > /dev/null <<'EOF'
/home/frappe/frappe3-bench/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 frappe frappe
    sharedscripts
    postrotate
        supervisorctl reload > /dev/null 2>&1 || true
    endscript
}
EOF
```

### 12. Backup Strategy

```bash
# Create backup script
sudo tee /usr/local/bin/frappe-backup.sh > /dev/null <<'EOF'
#!/bin/bash
set -e

SITE="schoolerp.local"
BENCH_DIR="/home/frappe/frappe3-bench"
BACKUP_DIR="/backups/frappe"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

cd $BENCH_DIR

# Full site backup (files + database)
bench --site $SITE backup --with-files

# Move to backup directory
mv $BENCH_DIR/sites/$SITE/private/backups/*_${DATE}*.json.gz $BACKUP_DIR/ 2>/dev/null || true
mv $BENCH_DIR/sites/$SITE/private/backups/*_${DATE}*.tar.gz $BACKUP_DIR/ 2>/dev/null || true

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete

echo "Backup completed: $DATE"
EOF

chmod +x /usr/local/bin/frappe-backup.sh

# Add to crontab (daily at 2 AM)
sudo crontab -l | { cat; echo "0 2 * * * /usr/local/bin/frappe-backup.sh >> /var/log/frappe-backup.log 2>&1"; } | sudo crontab -
```

### 13. Monitoring (Optional)

```bash
# Install Prometheus Node Exporter
sudo apt install -y prometheus-node-exporter

# Install Grafana (if needed)
# Configure dashboards for: CPU, Memory, Disk, MariaDB, Redis, Nginx, Frappe queue
```

## Post-Deployment Verification

```bash
# 1. Check site is accessible
curl -I https://schoolerp.local

# 2. Check school frontend
curl -I https://schoolerp.local/school

# 3. Verify apps installed
bench --site schoolerp.local list-apps

# 4. Run migrations
bench --site schoolerp.local migrate

# 5. Clear caches
bench --site schoolerp.local clear-cache
bench --site schoolerp.local clear-website-cache

# 6. Check scheduler
bench --site schoolerp.local doctor

# 7. Test scheduled jobs
bench --site schoolerp.local execute school.tasks.daily.send_fee_reminders

# 8. Test worker queues
bench --site schoolerp.local enqueue school.tasks.hourly.hostel_outpass_monitor
```

## Rollback Procedure

```bash
# 1. Stop services
sudo supervisorctl stop all

# 2. Restore database
gunzip -c /backups/frappe/schoolerp-local-database-YYYYMMDD_HHMMSS.sql.gz | mariadb -u root -p schoolerp_local

# 3. Restore files
tar -xzf /backups/frappe/schoolerp-local-files-YYYYMMDD_HHMMSS.tar.gz -C /home/frappe/frappe3-bench/sites/schoolerp.local/

# 4. Restore code (if needed)
cd /home/frappe/frappe3-bench/apps/school
git checkout <previous-tag>

# 5. Rebuild
bench --site schoolerp.local migrate
bench build --app school
bench --site schoolerp.local clear-cache

# 6. Start services
sudo supervisorctl start all
```

## Maintenance Windows

| Task | Frequency | Window |
|------|-----------|--------|
| OS Updates | Monthly | Saturday 2-4 AM |
| Frappe/ERPNext Updates | Quarterly | Saturday 2-6 AM |
| Database Maintenance | Weekly | Sunday 3 AM |
| Backup Verification | Monthly | First Saturday |
| SSL Renewal | Auto (90 days) | N/A |

## Emergency Contacts

| Role | Contact |
|------|---------|
| System Admin | admin@schoolerp.local |
| Frappe Developer | dev@schoolerp.local |
| Database Admin | dba@schoolerp.local |

## Security Checklist (Post-Deploy)

- [ ] HTTPS enforced with valid certificate
- [ ] `force_https: true` in site_config.json
- [ ] `developer_mode: 0` in site_config.json
- [ ] MariaDB bound to 127.0.0.1 only
- [ ] Redis password set, bound to 127.0.0.1
- [ ] Nginx security headers configured
- [ ] Fail2ban configured for SSH/Nginx
- [ ] Backup encryption enabled
- [ ] Backup offsite replication configured
- [ ] Log rotation working
- [ ] Monitoring alerts configured
- [ ] Firewall rules applied
- [ ] Non-root services running
- [ ] Regular vulnerability scanning scheduled