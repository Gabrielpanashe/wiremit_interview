# Wiremit Transfers Service

A small transfers service built for the Wiremit Graduate Trainee take-home practical. Customers send money in USD to recipients they have saved. The fee is 3% of the amount (minimum USD 2.00) and the customer pays amount plus fee. No real payments are made.

## What it does

- Creates a transfer after checking the customer, the recipient's owner and the amount, then saves it as PENDING with the fee and total calculated on the server.
- Returns one transfer, cancels a PENDING transfer, and lists a customer's transfers (newest first, optional status filter).
- Reports health, including whether the database is reachable.
- Includes a simple web page to create, view and cancel transfers.

## Stack

| Purpose | Choice |
|---|---|
| Language | Python 3.12 |
| API | FastAPI, Pydantic 2, Uvicorn |
| Database | PostgreSQL 16, SQLAlchemy 2 ORM, psycopg 3 |
| Tests | pytest, FastAPI TestClient |
| Frontend | Plain HTML, CSS and JavaScript, served by FastAPI |
| Infra | Docker, Docker Compose, GitHub Actions |

## Project structure

```
app/
  main.py          app, 400 validation handler, routers, static mount
  database.py      engine, session, get_db dependency
  models.py        ORM models (Customer, Recipient, Transfer)
  schemas.py       request/response models and TransferStatus
  fee.py           calculate_fee, the only place a fee is calculated
  services.py      business rules used by the routers
  routers/         health.py, transfers.py, customers.py
frontend/          index.html, style.css, script.js
tests/             conftest.py, test_fee.py, test_api.py
schema.sql         tables, constraints, indexes (source of truth)
sample_data.sql    fictional sample data
create_test_db.sql creates the wiremit_test database
queries.sql        the three reporting queries
Dockerfile, docker-compose.yml, .env.example, .github/workflows/tests.yml
```

## Prerequisites

- Docker Desktop and Git.
- Python 3.12, only to run the tests or the API outside Docker.
- Host ports 8000 (API) and 5433 (database) must be free. Change the database port with `POSTGRES_HOST_PORT`.

## Quick start

```powershell
git clone https://github.com/Gabrielpanashe/wiremit_interview.git
cd wiremit_interview
Copy-Item .env.example .env    # optional: the defaults are the same values
docker compose up --build
```

This starts PostgreSQL, loads the schema and sample data, and starts the API.

- Web page: http://localhost:8000
- API docs (Swagger): http://localhost:8000/docs

Sample data: customers 1 to 4. Recipients 1 and 2 belong to customer 1, recipient 3 to customer 2, recipient 4 to customer 3 and recipient 5 to customer 4.

The database init scripts run only when the data volume is empty. To reload the schema or sample data:

```powershell
docker compose down -v
docker compose up --build
```

## Running the tests

Inside Docker (the stack must be running):

```powershell
docker compose exec api pytest -v
```

Outside Docker (start only the database first):

```powershell
docker compose up -d db
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:TEST_DATABASE_URL = "postgresql+psycopg://wiremit:change_me@localhost:5433/wiremit_test"
pytest -v
```

The tests never touch the demo database. `conftest.py` refuses to run unless the database name ends in `_test`, and it rebuilds that database from `schema.sql` and `sample_data.sql` at the start of every run. The same tests run on every push in GitHub Actions against a throwaway PostgreSQL 16 service.

## Database

Three tables: `customers`, `recipients` (each belongs to one customer) and `transfers`. Every constraint is named so error messages are readable.

- Money is `NUMERIC(12,2)`. Status is checked against PENDING, PAID, FAILED, CANCELLED.
- Amount is limited to 10 to 1,000, the fee to at least 2, and `total = amount + fee`.
- **Ownership constraint:** `transfers_recipient_owner_fk` is a foreign key on `(recipient_id, customer_id)` pointing at `recipients (id, customer_id)`. The database itself refuses a transfer to another customer's recipient. The API checks first to give a clear message; the constraint is the safety net.
- Two indexes: `(customer_id, created_at DESC)` for the history endpoint, and a partial index on PENDING transfers for the stale-pending query.

### The three queries

```powershell
docker compose exec db psql -U wiremit -d wiremit -f /queries.sql
```

- (a) PENDING transfers older than 1 hour, with customer and recipient names, oldest first.
- (b) Total amount and fees per customer for the current calendar month in Harare time, highest total first.
- (c) Customers who have never sent a transfer, using `NOT EXISTS`.

On a fresh database (not near the 1st of a month) they return: (a) transfers 10, 1, 2; (b) Farai Dube 566.67 / 17.00, Nyasha Banda 453.33 / 13.60, Tariro Moyo 400.00 / 12.50; (c) Kudakwashe Phiri. Transfers created through the API or web page change these results.

## API

| Method and path | Purpose | Success | Errors |
|---|---|---|---|
| GET `/health` | Database reachability | 200 `{"status":"ok"}` | 503 if the database is unreachable |
| POST `/transfers` | Create a transfer. Body: `customerId`, `recipientId`, `amount` | 201 with the transfer | 400 invalid input, unknown customer or recipient, or recipient of another customer |
| GET `/transfers/{id}` | One transfer | 200 | 404 |
| PATCH `/transfers/{id}/cancel` | Cancel a PENDING transfer | 200 | 404, 409 if not PENDING |
| GET `/customers/{id}/transfers` | Customer history, newest first, optional `?status=` | 200 (empty list if none) | 404 unknown customer, 400 invalid status |

Every error body is `{"detail": "<message>"}`. Example (PowerShell):

```powershell
curl.exe -X POST http://localhost:8000/transfers -H "Content-Type: application/json" -d '{\"customerId\":1,\"recipientId\":1,\"amount\":\"100.00\"}'
```

Response (201):

```json
{"id":13,"customerId":1,"recipientId":1,"amount":"100.00","fee":"3.00","total":"103.00","status":"PENDING","createdAt":"2026-12-08T22:28:20.000407Z"}
```

## Fee

Fee = 3% of the amount, minimum USD 2.00, rounded to cents (half up). The calculation lives only in `app/fee.py` and uses `Decimal`, never float.

| Amount | 3% | Fee |
|---|---|---|
| 10.00 | 0.30 | 2.00 (minimum) |
| 50.00 | 1.50 | 2.00 (minimum) |
| 66.67 | 2.0001 | 2.00 (rounded) |
| 100.00 | 3.00 | 3.00 |
| 1000.00 | 30.00 | 30.00 |

The original function had four bugs: 0.3 is 30% not 3%; `fee == 2` compares instead of assigning, so the minimum never applied; `round(fee)` rounds to whole dollars; and float cannot hold cents exactly while Python's `round()` uses banker's rounding.

## Assumptions

- Currency is USD only. No real payments are made.
- The customer pays amount plus fee.
- The amount must be between 10.00 and 1,000.00 inclusive, with at most 2 decimal places.
- New transfers are always PENDING. Only PENDING transfers can be cancelled; any other status gives 409.
- The client never sends fee, total or status. A request with extra fields is rejected with 400.
- Invalid input returns 400, not FastAPI's default 422, as the brief asks. A customer or recipient missing from a POST body is 400 (bad input); an unknown customer or transfer in the URL path is 404.
- Money is returned as JSON strings such as `"103.00"` to avoid float rounding in clients. The API accepts the amount as a string or a number.
- Query (b) counts only PENDING and PAID transfers, because no fee is earned on FAILED or CANCELLED ones. "This month" is the current calendar month in Harare time (Africa/Harare).
- Sample data is fictional and its dates are relative to `now()`, so the queries return rows whichever day they are run. Close to the 1st of a month, relative dates can fall in the previous month and query (b) can differ from the results above.
- The service layer raises `HTTPException` directly, a deliberate simplification to avoid a separate layer of custom error classes in a small app.
- Cancelling takes a row lock, so two simultaneous cancel requests cannot both succeed.
- There is no authentication. Any caller can use any customer ID.

## How I worked

I used Claude Code as an AI assistant, which the brief allows. I worked through the tasks in stages, reviewed each stage, ran the checks myself, and I can explain all the code in this repository.

## Where I chose to focus and why

I focused on the backend: the transfer logic, the API, the tests and the database. This service moves money, so I wanted the rules to be correct and provable rather than the interface polished.

- **Logic:** the fee is calculated in one function using `Decimal`, with the four bugs in the original documented and tested. The server decides fee, total and status, and a request that tries to send them is rejected.
- **Database:** the rules are enforced in PostgreSQL as well as in code. The ownership foreign key, named CHECK constraints and `NUMERIC` money mean that even a bug in the API cannot save a transfer to the wrong customer's recipient or a wrong total.
- **API:** every error has the same `{"detail": "..."}` shape, with a clear message and the right status (400, 404, 409, 503). Cancelling takes a row lock so two requests cannot both succeed.
- **Tests:** 22 tests run against a separate database that is rebuilt from the real SQL files on every run. A guard refuses to run against any database not ending in `_test`, and CI runs the same suite on every push.

I kept the web page deliberately basic and checked it by hand only.

I could have spent more time in these same areas. In particular, the database constraints were proven by hand with failing inserts but have no automated test that bypasses the API, and the row lock is not tested with truly concurrent requests. The list below is what I would do next.

## Limitations and next steps

- Automated tests for the database constraints (inserting directly, not through the API) and for concurrent cancel requests.
- An idempotency key on `POST /transfers`, so a retried request cannot create a duplicate transfer.
- Authentication and authorisation, so a customer can only act on their own data.
- Alembic migrations instead of plain SQL scripts that run only on an empty volume.
- Pagination on the customer history endpoint.
- An audit trail of status changes.
- Structured logging.
- Automated tests for the web page.
