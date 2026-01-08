# Quick Start Guide

## Prerequisites

- Python 3.10 or higher
- PostgreSQL 12 or higher
- pip

## Installation Steps

### 1. Clone and Setup

```bash
cd "python backend developer"
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Setup Database

```bash
# Create database using psql
psql -U postgres
CREATE DATABASE github_analyzer_db;
\q
```

### 5. Configure Environment

```bash
# Copy example file
cp ENV_EXAMPLE .env

# Edit .env and update DATABASE_URL with your credentials
# Example: DATABASE_URL=postgresql+psycopg2://postgres:password@localhost:5432/github_analyzer_db
```

### 6. Run Migrations

```bash
alembic upgrade head
```

### 7. Run Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 8. Access API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/integration/test_api.py -v
```

## Example API Calls

### Create Repository

```bash
curl -X POST "http://localhost:8000/api/v1/repositories" \
  -H "Content-Type: application/json" \
  -d '{"owner": "facebook", "name": "react"}'
```

### Get Repository

```bash
curl -X GET "http://localhost:8000/api/v1/repositories/facebook/react"
```

### Update Repository

```bash
curl -X PUT "http://localhost:8000/api/v1/repositories/facebook/react" \
  -H "Content-Type: application/json" \
  -d '{"owner": "facebook", "name": "react"}'
```

### Delete Repository

```bash
curl -X DELETE "http://localhost:8000/api/v1/repositories/facebook/react"
```

## Project Structure

```
github-analyzer-api/
├── app/
│   ├── api/routes/          # API endpoints
│   ├── core/                # Core components (exception handlers)
│   ├── models/              # SQLAlchemy models
│   ├── repositories/        # Data access layer
│   ├── schemas/             # Pydantic schemas
│   ├── services/            # Business logic
│   ├── config.py            # Configuration
│   ├── database.py          # Database setup
│   ├── exceptions.py        # Custom exceptions
│   └── main.py              # FastAPI app
├── alembic/                 # Database migrations
├── tests/                   # Test suite
│   ├── unit/               # Unit tests
│   └── integration/        # Integration tests
└── requirements.txt        # Python dependencies
```

## Troubleshooting

### Database Connection Issues

- Verify PostgreSQL is running: `pg_isready`
- Check DATABASE_URL in .env file
- Ensure database exists: `psql -U postgres -l`

### Migration Issues

- Check alembic.ini configuration
- Verify DATABASE_URL is set correctly
- Run: `alembic current` to check migration status

### GitHub API Rate Limits

- GitHub API allows 60 requests/hour for unauthenticated requests
- Add GITHUB_TOKEN to .env for higher limits (future enhancement)
- Monitor rate limit headers in responses

