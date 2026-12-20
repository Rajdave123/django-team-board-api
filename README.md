# TeamBoard

A Django REST Framework backend for a B2B knowledge base. Companies register, authenticate with JWTs or their issued API key for searches, and receive matching Q&A entries. Each successful search records its company, term, and result count. Platform administrators can retrieve usage statistics.

## Requirements

- Python 3.12 or newer
- Docker with Docker Compose
- Postman, or Newman to run the included collection from the command line

## Local setup

Run these commands from the TeamBoard directory in PowerShell.

~~~powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

Edit .env before starting. Replace the example Django and JWT signing keys with separate long random values and set a local PostgreSQL password. The database name, user, password, host, and port are read from .env. Keep .env private. For example, generate a key with

~~~powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

Start PostgreSQL, apply migrations, and seed the knowledge base.

~~~powershell
docker compose up -d db
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_kb
.\.venv\Scripts\python.exe manage.py runserver
~~~

The API listens at http://127.0.0.1:8000. The seed command creates 14 entries across five categories and can be run again without duplicating questions.

### Inspect PostgreSQL with pgAdmin

Set PGADMIN_EMAIL and PGADMIN_PASSWORD in .env, then run

~~~powershell
docker compose --profile tools up -d pgadmin
~~~

Open http://127.0.0.1:5050 and sign in using those values. Register a server with host `db`, port `5432`, and the PostgreSQL database and credentials from .env. The tables are `api_company`, `api_kbentry`, and `api_querylog`.

## API

| Method | Path | Authentication |
| --- | --- | --- |
| POST | /api/auth/register/ | Public |
| POST | /api/auth/login/ | Public |
| POST | /api/kb/query/ | Bearer JWT or X-API-Key |
| GET | /api/admin/usage-summary/ | Bearer JWT and company admin role |

Register with JSON containing `username`, `password`, `company_name`, and `email`. The response contains `username`, `company_name`, `api_key`, and `access`. Registration always assigns the client role. Login accepts `username` and `password` and returns `access`, `company_name`, and `api_key`.

For a search, send `{"search": "JWT"}` with either `Authorization: Bearer <access>` or `X-API-Key: <api_key>`. Search matches text in questions and answers without regard to case. The response contains `search`, `count`, and `results`. An empty match returns 200 with an empty list and is logged. Missing or blank searches return 400. The server derives the company from the authenticated user.

The usage summary returns total query count, distinct companies that have queried, and the five most frequent search terms. Terms are grouped by their stored spelling. Clients receive 403.

### Create a platform administrator

Create a user through the trusted operator shell and assign the company role. A Django staff or superuser flag alone does not grant API admin access.

~~~powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py set_company_role <username> admin
~~~

Replace `<username>` with the created username. The Django admin at /django-admin/ can also manage company roles and knowledge entries.

## Postman

Import [TeamBoard.postman_collection.json](postman/TeamBoard.postman_collection.json). Seed the KB and create a platform administrator first. Set the collection variables `base_url`, `admin_username`, and `admin_password` locally. Run the collection in order. The registration request generates a unique username and subsequent requests reuse the returned credentials. Do not share populated tokens or passwords.

The collection covers registration, duplicate usernames, login, invalid credentials, unauthenticated access, search, blank searches, empty results, client denial, admin login, usage statistics, and API-key authentication.

With Newman installed, run

~~~powershell
newman run postman/TeamBoard.postman_collection.json --env-var "admin_username=<username>" --env-var "admin_password=<password>"
~~~

The collection is in Postman Collection v2.1 format and has been verified with Newman. It was authored as JSON and has not been re-exported through the Postman desktop application.

## Tests

The isolated test configuration uses in-memory SQLite. PostgreSQL remains the default for normal commands.

~~~powershell
$env:DJANGO_SETTINGS_MODULE = "teamboard.test_settings"
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
Remove-Item Env:DJANGO_SETTINGS_MODULE
~~~

Tests cover authentication, role enforcement, search and logging, registration signals, and repeatable seeding. For PostgreSQL validation, run migrations and the collection against the Docker database as described above.

## Operational notes

Use HTTPS in deployment and keep signing keys, database credentials, and API keys confidential. The specified Company model stores API keys directly so login can return them. Restrict database and admin access accordingly. The JWT access token expires after 30 minutes, and clients can log in again to obtain another. Production deployments should configure appropriate TLS termination, allowed hosts, request throttling, backups, and credential rotation.

Stop the local services with `docker compose down`. The named database volume persists across restarts.
