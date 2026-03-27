#!/bin/bash
echo "📥 Pulling latest code..." cd /mnt/c/Users/Stock/Desktop/500 || exit git pull origin main echo "📦 
Activating venv..." source venv/bin/activate echo "📦 Installing dependencies..." pip install -r 
requirements.txt echo "🔄 Restarting Gunicorn..." sudo systemctl restart gunicorn-kvallsegling echo "✅ Deploy 
completed" chmod +x deploy.sh pip freeze > requirements.txt sudo visudo flutthab ALL=(ALL) NOPASSWD: 
/bin/systemctl restart gunicorn-kvallsegling ./deploy.sh Ты → git push → GitHub Actions → SSH → WSL → deploy.sh 
→ перезапуск Gunicorn ssh-keygen -t ed25519 -C "deploy" cat ~/.ssh/id_ed25519.pub
nano ~/.ssh/authorized_keys
