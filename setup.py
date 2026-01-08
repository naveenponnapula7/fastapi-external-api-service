"""Setup script for GitHub Repository Analyzer API."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="github-analyzer-api",
    version="1.0.0",
    author="Python Backend Engineer",
    description="A production-quality REST API for analyzing GitHub repositories",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "fastapi==0.109.0",
        "uvicorn[standard]==0.27.0",
        "sqlalchemy==2.0.25",
        "alembic==1.13.1",
        "psycopg2-binary==2.9.9",
        "pydantic==2.5.3",
        "pydantic-settings==2.1.0",
        "python-dotenv==1.0.0",
        "httpx==0.26.0",
    ],
    extras_require={
        "dev": [
            "pytest==7.4.4",
            "pytest-asyncio==0.23.3",
            "pytest-cov==4.1.0",
        ],
    },
)

