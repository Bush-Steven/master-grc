# SentinelGRC — Kali Linux Phase 1

This package prepares a local development environment and a minimal FastAPI/PostgreSQL connection test.

## 1. Kali prerequisites

```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt install -y python3 python3-venv python3-pip nodejs npm postgresql postgresql-contrib git curl wget unzip build-essential
```

Verify:
```bash
python3 --version
node --version
npm --version
psql --version
git --version
```

## 2. Start PostgreSQL

```bash
sudo systemctl enable --now postgresql
sudo systemctl status postgresql
```

Create a local development database and role:
```bash
sudo -u postgres psql
```

At the `postgres=#` prompt:
```sql
CREATE USER sentinel_user WITH PASSWORD 'CHANGE_THIS_LOCAL_PASSWORD';
CREATE DATABASE sentinelgrc OWNER sentinel_user;
\q
```

Use a unique local password. Do not reuse it elsewhere or commit it to Git.

## 3. Configure the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and replace the local database password.

## 4. Run the API

```bash
uvicorn app.main:app --reload
```

Open:
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/health/database
- http://127.0.0.1:8000/docs

## 5. Frontend scaffold

In another terminal, from the project root:
```bash
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*"
cd frontend
npm run dev
```

Open http://localhost:3000.

## Important
This phase is local development only. The database health endpoint is not a substitute for authentication. Do not expose this API to the internet or use real customer data yet. Authentication, tenant authorization, RLS, migrations, secure evidence handling and production configuration are later required phases.
