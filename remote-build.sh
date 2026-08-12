if [ -d scripts ]; then chmod +x scripts/*.sh 2>/dev/null || true; fi

if [ ! -d .venv ]; then
  python -m venv .venv
fi

.venv/bin/pip install -r requirements.txt
pm2 restart wol-api || pm2 start .venv/bin/python --name 'wol-api' -- -m uvicorn main:app --host 0.0.0.0 --port 8000
pm2 save
