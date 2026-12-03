# Master GRC

Master GRC is a full-stack Governance, Risk, and Compliance (GRC) application scaffold. It combines a FastAPI/PostgreSQL backend with a Next.js frontend for building tenant-aware security and compliance workflows.

> **Development status:** This repository is currently a local development scaffold. Production authentication, authorization, tenant isolation, and evidence security controls have not yet been fully implemented.

## Technology

- **Backend:** Python, FastAPI, SQLAlchemy, Alembic
- **Database:** PostgreSQL
- **Frontend:** Next.js, React, TypeScript, Tailwind CSS
- **Integrations:** Supabase and OpenAI Agents SDK dependencies

## Repository structure

```text
backend/       FastAPI application, configuration, migrations, and scripts
frontend/      Next.js web application
database/      PostgreSQL setup and database notes
docs/          Architecture and security documentation
```

## Prerequisites

- Python 3
- Node.js and npm
- PostgreSQL
- Git

For Kali Linux:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip postgresql postgresql-contrib nodejs npm git curl
```

## Database setup

Start PostgreSQL:

```bash
sudo systemctl enable --now postgresql
sudo systemctl status postgresql
```

Create a development role and database:

```bash
sudo -u postgres psql
```

```sql
CREATE USER master_grc_user WITH PASSWORD 'CHANGE_THIS_LOCAL_PASSWORD';
CREATE DATABASE master_grc OWNER master_grc_user;
\q
```

Use a unique local password and never commit it to source control.

## Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Update `backend/.env` with the development database credentials:

```dotenv
APP_NAME=Master GRC API
APP_ENV=development
DATABASE_URL=postgresql+psycopg://master_grc_user:CHANGE_THIS_LOCAL_PASSWORD@localhost:5432/master_grc
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Available endpoints typically include:

- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/health/database
- http://127.0.0.1:8000/docs

Run database migrations when migrations are available:

```bash
alembic upgrade head
```

## Frontend setup

From the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

## Available scripts

### Frontend

```bash
npm run dev    # Start the development server
npm run build  # Create a production build
npm run start  # Run the production build
npm run lint   # Run ESLint
```

### Backend

```bash
uvicorn app.main:app --reload
alembic upgrade head
```

## Security before production

Before exposing Master GRC to production or onboarding customers, complete the requirements in [docs/SECURITY-GATES.md](docs/SECURITY-GATES.md), including:

- Authentication and role-based authorization
- Cross-tenant access prevention and PostgreSQL Row-Level Security
- Private evidence storage with short-lived signed URLs
- Upload validation and malware scanning
- Append-only audit events
- Secure secret management and HTTPS configuration
- Backup restoration testing
- Independent security review

## Contributing

1. Create a feature branch.
2. Keep credentials and secrets out of commits.
3. Run backend and frontend checks before submitting changes.
4. Add tests for authentication, authorization, and tenant isolation behavior.

## License

No license has been specified for this repository.
