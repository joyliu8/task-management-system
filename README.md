# Task Management System

A RESTful backend application built for the Backend Development Assignment. Users can register, log in, and create, retrieve, update, and delete their own tasks. The project provides an interactive API through Swagger UI; no frontend is required.

## Technology stack

- Python
- FastAPI and Uvicorn
- SQLAlchemy and SQLite
- Pydantic for input validation
- PyJWT for JWT access tokens
- pwdlib with Argon2 for password hashing

## Project structure

```text
Task Management/
├── main.py       # Task routes, middleware, and exception handlers
├── database.py   # Database engine, sessions, and connection
├── models.py     # User and Task database models
├── schemas.py    # Request and response schemas
├── auth.py       # Registration, login, and authentication
└── README.md    # Project documentation
```

The SQLite database file (`tasks.db`) is created automatically when the application runs.

## Installation and setup

Open a terminal in the project directory. Install Python if it is not already installed.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install fastapi uvicorn sqlalchemy "pwdlib[argon2]" PyJWT email-validator
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

### macOS

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install fastapi uvicorn sqlalchemy "pwdlib[argon2]" PyJWT email-validator
./.venv/bin/python -m uvicorn main:app --reload
```

The Windows setup was used for development and manual testing. The macOS commands are provided for portability but have not been independently tested.

Open [Swagger UI](http://127.0.0.1:8000/docs) in a browser to interact with the API.

## Database design

The database has two tables:

| Table | Fields |
| --- | --- |
| users | id, username, email, password (hashed), created_at |
| tasks | id, user_id, title, description, status, priority, created_at, updated_at |

One user can have multiple tasks. Each task belongs to one user through the foreign key `tasks.user_id`. Usernames and email addresses are unique. SQLite stores data locally across application restarts as long as the database file is retained.

## API endpoints

| Method | Endpoint | Description | Success status |
| --- | --- | --- | --- |
| POST | /api/auth/register | Register a user | 201 |
| POST | /api/auth/login | Log in and receive a JWT | 200 |
| GET | /api/auth/me | Retrieve current user profile | 200 |
| POST | /api/tasks | Create a task | 201 |
| GET | /api/tasks | List personal tasks | 200 |
| GET | /api/tasks/{task_id} | Retrieve one task | 200 |
| PATCH | /api/tasks/{task_id} | Update a task | 200 |
| DELETE | /api/tasks/{task_id} | Delete a task | 204 |

### Authentication and task ownership

Register with a username, valid email address, and a password of at least eight characters. Log in with your username and password to obtain an access token. In Swagger UI, select **Authorize** and enter the token without quotation marks or the Bearer prefix. Protected requests then include the header `Authorization: Bearer <token>`.

Access tokens expire after 30 minutes. Passwords are hashed rather than stored in plaintext, and password hashes are excluded from responses. Middleware protects task endpoints, and ownership checks prevent users from accessing another user's tasks. Task ownership is assigned from the authenticated user rather than a client-supplied user ID.

Do not share access tokens, real passwords, or a JWT signing secret in a repository.

### Example task creation

```json
{
  "title": "Learn Python",
  "description": "Complete backend assignment",
  "priority": "high"
}
```

Status values: `pending`, `in_progress`, `completed`.

Priority values: `low`, `medium`, `high`.

### Search, filtering, sorting, and pagination

`GET /api/tasks` supports the following query parameters:

| Parameter | Description |
| --- | --- |
| status | Filter by task status |
| priority | Filter by priority |
| search | Case-insensitive partial title matching |
| sort | Sort by creation date (`created_at`) |
| order | `asc` or `desc` |
| page | Page number (default: 1) |
| limit | Maximum tasks per page (default: 10) |

Example: `GET /api/tasks?status=pending&priority=high&page=1&limit=10`

The response contains `data`, `total`, `page`, `limit`, and `total_pages`.

## Error handling

| Status | Meaning |
| --- | --- |
| 400 | Invalid request data or query parameters |
| 401 | Missing, invalid, or expired token; incorrect login credentials |
| 403 | Access to another user's task is forbidden |
| 404 | Task not found |
| 409 | Duplicate username or email |
| 500 | Internal server error |

Errors use a consistent JSON response structure, for example:

```json
{
  "success": false,
  "message": "Task not found"
}
```

## Manual API testing

The following test scenarios were completed manually using Swagger UI during development. Results are based on the developer's reported local test runs.

| Test scenario | Expected result | Result |
| --- | --- | --- |
| Successful registration | 201 | Pass |
| Duplicate registration | 409 | Pass |
| Successful login | 200 with token | Pass |
| Incorrect login credentials | 401 | Pass |
| Current user profile | 200 | Pass |
| Create task | 201 | Pass |
| Retrieve task list and individual task | 200 | Pass |
| Update task | 200 | Pass |
| Delete own task | 204 | Pass |
| Retrieve deleted task | 404 | Pass |
| Access without token | 401 | Pass |
| User B retrieves, updates, or deletes User A's task | 403 | Pass |
| User B lists tasks without seeing User A's tasks | 200, no other user's tasks | Pass |
| Search and filtering | Matching tasks only | Pass |
| Pagination and sorting | Correct page and order | Pass |
| Invalid task priority | 400 | Pass |

These are manual functional tests, not an automated test suite.

## Scope

This project is a local learning backend. Production deployment, automated tests, and the optional bonus features are outside the documented scope.
