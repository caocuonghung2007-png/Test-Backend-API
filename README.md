# Test Backend API

A backend API built with **FastAPI**, providing user authentication (register/login/logout/refresh token), file management on **Cloudflare R2 (S3-compatible)**, and a **PostgreSQL** database with schema migrations via **Alembic**.

## Features

- **Authentication:** Register, login, logout, and refresh access tokens using refresh tokens.
- **Security:** Passwords hashed with Argon2 (`pwdlib`), JWT signed with `SECRET_KEY`, revoked token tracking.
- **File Storage:** Generate presigned URLs to upload and view files on Cloudflare R2 via `boto3` / `botocore`.
- **Database:** PostgreSQL with SQLAlchemy (async) and Alembic migrations.
- **Frontend:** Simple HTML/JS/CSS frontend for register and login.
- **Containerization:** Dockerfile included for building and running with Docker.
- **Dependency Management:** Uses `uv` for installation and locking (see `uv.lock`).

## Tech Stack

| Layer | Technology | Version |
|-------|------------|---------|
| Language | Python | 3.13 |
| Web Framework | FastAPI | >= 0.165.2 |
| ASGI Server | Uvicorn | >= 0.55.0 |
| Database | PostgreSQL + SQLAlchemy | async |
| Migrations | Alembic | >= 1.20.1 |
| Password Hashing | pwdlib (argon2) | >= 0.4.2 |
| JWT | pyjwt | >= 2.15.1 |
| Environment Variables | python-dotenv | >= 0.9.9 |
| Cloud Storage | boto3 / botocore (S3-compatible: Cloudflare R2) | >= 1.44.21 |
| Package Manager | uv | >= 0.13.10 |
| Container | Docker | - |

## Prerequisites

- Python **3.13** or higher
- [uv](https://github.com/astral-sh/uv) (recommended) or pip
- A running PostgreSQL instance (local or Docker)
- A Cloudflare R2 account (for file storage)

## Installation

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd test
```
### 2. Install dependencies

Using `uv`:

```bash
uv sync --dev
```

Using `pip`:

```bash
pip install -e .
```

## Environment Setup

Copy your local `.env` to a template and replace real values with placeholders, or create `src/test/backend/app/.env.example` manually:

```bash
POSTGRESQL=postgresql+psycopg2://postgres:your_password@localhost:5432/postgres
SECRET_KEY=your_very_long_random_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRED_MINUTES=3
REFRESH_TOKEN_EXPRED_DAYS=7
S3_ENDPOINT_URL=https://<account_id>.r2.cloudflarestorage.com
S3_ACCESS_KEY=your_r2_access_key_id
S3_SECRET_KEY=your_r2_secret_access_key
S3_BUCKET_NAME=your_bucket_name
```
Then copy it to `.env` for local development:

``` bash
cp src/test/backend/app/.env.example src/test/backend/app/.env
```
## Database Migrations

Run Alembic migrations to create the database schema:

```bash
uv run alembic upgrade head
```

Or with pip:

```bash
alembic upgrade head
```
## Running the Application

### With `uv` (recommended)

```bash
uv run uvicorn src.test.backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### With `pip`

```bash
uvicorn src.test.backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
## Running with Docker

### Build the image

```bash
docker build -t test-backend .
```

### Run the container

```bash
docker run -p 8000:8000 --env-file src/test/backend/app/.env test-backend
```
### Frontend
A simple frontend is located in src/test/frontend/:

main.html – Register and Login pages
js/main.js – Calls the backend API at http://localhost:8000
css/style.css – Basic styling
Open main.html directly in your browser or serve it with any static file server.

API Endpoints (Summary)
Method	Endpoint	Description
POST	/register	Register a new user
POST	/login	Login and receive access_token + refresh_token
POST	/logout	Revoke refresh token (logout)
POST	/refresh	Get a new access token using a refresh token
POST	/files/...	File operations (presigned URLs, etc.)
See the interactive docs at /docs after starting the server.

### Testing
```bash
uv run pytest
```
### Security Notes
.env contains sensitive values (database password, SECRET_KEY, S3 credentials). Do not push it to GitHub.
The .env.example file is provided so teammates can copy and configure their own environment.
If secrets are accidentally committed, rotate them immediately and purge them from Git history.

### Author
Cuong Hung — haiteo123@gmail.com