# GitHub Repository Analyzer API

A production-quality REST API built with FastAPI and PostgreSQL that analyzes GitHub repositories by fetching their metadata and statistics from the GitHub API.

## 📋 Table of Contents

1. [Problem Understanding & Assumptions](#1-problem-understanding--assumptions)
2. [Design Decisions](#2-design-decisions)
3. [Solution Approach](#3-solution-approach)
4. [Error Handling Strategy](#4-error-handling-strategy)
5. [How to Run the Project](#5-how-to-run-the-project)

---

## 1️⃣ Problem Understanding & Assumptions

### Interpretation of Requirements

This project implements a REST API service that:
- Persists GitHub repository analysis data in PostgreSQL
- Integrates with the GitHub REST API (external API)
- Enforces strict validation and error handling
- Follows clean architecture principles
- Includes comprehensive testing

### Chosen Use Case: GitHub Repository Analyzer

**Why GitHub Repository Analyzer?**

1. **Real-world relevance**: Many applications need to track and analyze repository metrics
2. **External API availability**: GitHub API is well-documented, publicly accessible, and doesn't require authentication for public repositories
3. **Data complexity**: Repository data has multiple attributes (stars, forks, languages, etc.) that demonstrate validation needs
4. **Practical scenarios**: Useful for dashboards, monitoring tools, and analytics platforms

### Mandatory Assumptions

1. **External API Reliability**
   - GitHub API may experience rate limiting (60 requests/hour for unauthenticated requests)
   - Network timeouts are possible
   - API may temporarily return 503 errors
   - **Solution**: Implement retry logic with exponential backoff and graceful degradation

2. **Authentication Decisions**
   - No user authentication required for this MVP (can be extended later)
   - GitHub API calls use unauthenticated requests (can be upgraded to use tokens for higher rate limits)
   - **Solution**: Design is extensible - can add JWT/auth middleware later

3. **Data Consistency Rules**
   - Repository data fetched from GitHub is considered authoritative
   - Updates overwrite existing data (no versioning for MVP)
   - Owner/repo name combination must be unique
   - **Solution**: Unique constraint on (owner, name) in database

4. **Ambiguity Resolutions**
   - **PUT endpoint behavior**: Updates all fields (not partial updates) - can be extended to PATCH later
   - **Repository identifier**: Using owner/name pair instead of database ID in API for better UX
   - **External API timing**: External API is called during GET requests to fetch fresh data, not just on creation

---

## 2️⃣ Design Decisions

### Database Schema

**Table: `repositories`**

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | SERIAL PRIMARY KEY | Primary Key | Auto-increment ID |
| owner | VARCHAR(100) | NOT NULL | Repository owner username |
| name | VARCHAR(100) | NOT NULL | Repository name |
| full_name | VARCHAR(201) | NOT NULL, UNIQUE | owner/name combination |
| description | TEXT | | Repository description |
| language | VARCHAR(50) | | Primary programming language |
| stars_count | INTEGER | DEFAULT 0, CHECK >= 0 | Number of stars |
| forks_count | INTEGER | DEFAULT 0, CHECK >= 0 | Number of forks |
| open_issues_count | INTEGER | DEFAULT 0, CHECK >= 0 | Number of open issues |
| default_branch | VARCHAR(100) | | Default branch name |
| created_at | TIMESTAMP | NOT NULL | Repository creation time (from GitHub) |
| updated_at | TIMESTAMP | NOT NULL, DEFAULT NOW() | Last update time in our DB |
| fetched_at | TIMESTAMP | NOT NULL | When we last fetched from GitHub API |

**Indexes:**
- Primary key on `id`
- Unique index on `full_name` (owner + name)
- Index on `owner` for faster lookups
- Index on `language` for filtering/aggregation queries

**Relations:**
- Currently standalone (can be extended with user associations, tags, etc.)

### Project Structure & Reasoning

```
github-analyzer-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── database.py             # Database connection & session management
│   ├── exceptions.py           # Custom exception classes
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       └── repositories.py # API endpoint definitions
│   ├── models/
│   │   ├── __init__.py
│   │   └── repository.py       # SQLAlchemy ORM models
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── repository.py       # Pydantic request/response schemas
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── repository_repo.py  # Data access layer
│   ├── services/
│   │   ├── __init__.py
│   │   ├── github_service.py   # External API integration
│   │   └── repository_service.py # Business logic
│   └── core/
│       ├── __init__.py
│       └── exceptions.py       # Exception handlers
├── alembic/                    # Database migrations
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Pytest configuration
│   ├── unit/
│   │   ├── test_services.py
│   │   ├── test_repositories.py
│   │   └── test_validators.py
│   └── integration/
│       └── test_api.py         # API endpoint tests
├── .env.example
├── .gitignore
├── requirements.txt
├── alembic.ini
└── README.md
```

**Reasoning:**
- **Layered Architecture**: Clear separation between API, business logic, and data access
- **Dependency Injection**: Services and repositories injected via FastAPI dependencies
- **Testability**: Each layer can be tested independently with mocked dependencies
- **Scalability**: Easy to add new features (new routes, services, models) without affecting existing code

### Validation Strategy

Beyond basic Pydantic type validation:

1. **Repository Name Format**
   - Custom validator ensuring owner/name matches GitHub's rules (alphanumeric, hyphens, underscores)
   - Maximum length enforcement (100 chars each)

2. **Count Validations**
   - Non-negative integers for stars, forks, issues
   - Default values where appropriate

3. **URL Validation**
   - GitHub API URLs validated before requests

4. **State Validation**
   - Prevent invalid transitions (e.g., deleting non-existent repository)

5. **Database Constraints**
   - Unique constraint on full_name
   - Foreign key constraints (if extended)

### External API Handling Strategy

**GitHub API Integration:**

1. **Centralized Service**: `GithubService` handles all GitHub API interactions
2. **Retry Logic**: Exponential backoff with configurable attempts
3. **Timeout Handling**: Configurable timeout (default 10 seconds)
4. **Rate Limiting**: Detects 403 rate limit errors and returns meaningful errors
5. **Error Mapping**: Maps GitHub API errors to our domain exceptions
6. **Caching Consideration**: Database acts as cache - we update on GET requests

**Error Scenarios Handled:**
- Network timeouts
- 404 (repository not found)
- 403 (rate limited)
- 500 (GitHub API errors)
- Connection errors

---

## 3️⃣ Solution Approach

### Step-by-Step Data Flow

#### **POST /repositories** (Create)

```
1. Request received → FastAPI route handler
2. Pydantic validates request body (owner, name)
3. Route calls RepositoryService.create_repository()
4. Service checks if repository exists in DB (RepositoryRepo)
5. Service calls GithubService.fetch_repository_data()
   a. Constructs GitHub API URL
   b. Makes HTTP GET request with timeout
   c. Handles retries if needed
   d. Parses response
6. Service transforms GitHub data to our schema
7. RepositoryRepo saves to database
8. Service returns repository schema
9. Route returns 201 Created with response body
```

#### **GET /repositories/{owner}/{name}** (Retrieve)

```
1. Request received → FastAPI route handler
2. Route validates path parameters (owner, name)
3. Route calls RepositoryService.get_repository()
4. Service checks if repository exists in DB
5. Service calls GithubService.fetch_repository_data() [External API call]
6. Service updates repository record with fresh data
7. RepositoryRepo updates database
8. Service returns repository schema
9. Route returns 200 OK with response body
```

#### **PUT /repositories/{owner}/{name}** (Update)

```
1. Request received → FastAPI route handler
2. Pydantic validates request body and path parameters
3. Route calls RepositoryService.update_repository()
4. Service checks if repository exists in DB
5. Service calls GithubService.fetch_repository_data() [External API call]
6. Service updates repository record with fresh data
7. RepositoryRepo updates database
8. Service returns repository schema
9. Route returns 200 OK with response body
```

#### **DELETE /repositories/{owner}/{name}** (Delete)

```
1. Request received → FastAPI route handler
2. Route validates path parameters
3. Route calls RepositoryService.delete_repository()
4. Service checks if repository exists in DB
5. If exists, RepositoryRepo deletes from database
6. If not exists, raises NotFoundException
7. Route returns 200 OK with confirmation message
```

---

## 4️⃣ Error Handling Strategy

### Global Exception Handlers

**FastAPI Exception Handlers:**

1. **NotFoundException** → 404 Not Found
   - Custom message: "Repository not found"
   - Logs warning

2. **ValidationError** → 422 Unprocessable Entity
   - Pydantic validation errors
   - Detailed field-level error messages

3. **GithubAPIError** → 502 Bad Gateway
   - GitHub API failures
   - Includes error message from API

4. **DatabaseError** → 500 Internal Server Error
   - Database connection issues
   - Transaction failures
   - Logs critical errors

5. **Exception** (catch-all) → 500 Internal Server Error
   - Unexpected errors
   - Logs with full traceback

### DB Failures

- **Connection Errors**: Retry connection with exponential backoff
- **Transaction Errors**: Rollback and return 500 error
- **Constraint Violations**: Map to 409 Conflict (for unique violations)

### External API Downtime

- **Timeout**: Configurable timeout (default 10s), returns 504 Gateway Timeout
- **Network Errors**: Retry with exponential backoff (3 attempts)
- **Rate Limiting**: Detect 403 with rate limit headers, return 429 Too Many Requests
- **API Errors (5xx)**: Retry with backoff, then return 502 Bad Gateway

### Retry Mechanism

- **Max Attempts**: 3 (configurable)
- **Initial Delay**: 1 second
- **Backoff**: Exponential (1s, 2s, 4s)
- **Conditions**: Only retries on timeout, connection errors, or 5xx responses

---

## 5️⃣ How to Run the Project

### Prerequisites

- Python 3.10 or higher
- PostgreSQL 12 or higher
- pip (Python package manager)

### Local Setup Instructions

#### 1. Clone and Navigate

```bash
cd "python backend developer"
```

#### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 4. Set Up PostgreSQL Database

```bash
# Create database (using psql)
psql -U postgres
CREATE DATABASE github_analyzer_db;
\q
```

#### 5. Configure Environment Variables

```bash
# Copy example file
cp .env.example .env

# Edit .env with your database credentials
# Update DATABASE_URL with your PostgreSQL connection string
```

**Example `.env` file:**
```
DATABASE_URL=postgresql+psycopg2://postgres:password@localhost:5432/github_analyzer_db
```

#### 6. Run Database Migrations

```bash
# Initialize Alembic (if first time)
alembic init alembic

# Create initial migration
alembic revision --autogenerate -m "Create repositories table"

# Apply migrations
alembic upgrade head
```

#### 7. Run the Application

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

### API Documentation

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Example API Calls

#### 1. Create Repository (POST)

```bash
curl -X POST "http://localhost:8000/repositories" \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "facebook",
    "name": "react"
  }'
```

**Expected Response (201 Created):**
```json
{
  "id": 1,
  "owner": "facebook",
  "name": "react",
  "full_name": "facebook/react",
  "description": "The library for web and native user interfaces",
  "language": "JavaScript",
  "stars_count": 220000,
  "forks_count": 45000,
  "open_issues_count": 1200,
  "default_branch": "main",
  "created_at": "2013-05-24T16:15:54Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "fetched_at": "2024-01-15T10:30:00Z"
}
```

#### 2. Get Repository (GET)

```bash
curl -X GET "http://localhost:8000/repositories/facebook/react"
```

**Expected Response (200 OK):**
```json
{
  "id": 1,
  "owner": "facebook",
  "name": "react",
  "full_name": "facebook/react",
  "description": "The library for web and native user interfaces",
  "language": "JavaScript",
  "stars_count": 220150,
  "forks_count": 45100,
  "open_issues_count": 1195,
  "default_branch": "main",
  "created_at": "2013-05-24T16:15:54Z",
  "updated_at": "2024-01-15T10:35:00Z",
  "fetched_at": "2024-01-15T10:35:00Z"
}
```

#### 3. Update Repository (PUT)

```bash
curl -X PUT "http://localhost:8000/repositories/facebook/react" \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "facebook",
    "name": "react"
  }'
```

**Expected Response (200 OK):** Same as GET response

#### 4. Delete Repository (DELETE)

```bash
curl -X DELETE "http://localhost:8000/repositories/facebook/react"
```

**Expected Response (200 OK):**
```json
{
  "message": "Repository 'facebook/react' deleted successfully"
}
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/integration/test_api.py

# Run with verbose output
pytest -v
```

### Docker Setup (Optional)

If you prefer Docker:

```bash
# Build and run with docker-compose (if docker-compose.yml provided)
docker-compose up -d
```

---

## 🧪 Testing Strategy

### Unit Tests
- Service layer logic
- Repository layer data access
- Validation logic
- External API service (mocked)

### Integration Tests
- Full API endpoint testing with test database
- Database operations
- Error scenarios

### Test Coverage Target
- Aim for 80%+ coverage
- Focus on critical paths (business logic, error handling)

---

## 📝 Notes

- All timestamps are in UTC
- Repository data is fetched from GitHub API on GET and PUT operations
- Rate limiting: GitHub API allows 60 requests/hour for unauthenticated requests
- For production, consider adding GitHub API token for higher rate limits

---

## 🚀 Future Enhancements

- Authentication & Authorization (JWT)
- Repository search and filtering
- Pagination for list endpoints
- Caching layer (Redis)
- Webhooks for repository updates
- Background tasks for periodic data refresh
- Repository comparison features

---

## 📄 License

This project is created for assessment purposes.

