# Spec Delta: runtime-environment

## Purpose
Defines how Mansoub starts locally and in a single container: which services it needs, where it stores data, and how startup failures surface.

## ADDED Requirements

### Requirement: Starts with no external services
The application SHALL start and serve the Command Center and its API with only Python dependencies installed, with no database server, message broker, or LLM key configured.

#### Scenario: Fresh checkout, no environment variables
- **WHEN** the API starts with no `DATABASE_URL`, `REDIS_URL`, or `GROQ_API_KEY` set
- **THEN** `GET /` returns 200
- **AND** `GET /api/v1/topology` returns at least one node within 60 seconds of process start

### Requirement: Local file database by default
When `DATABASE_URL` is not set, the application SHALL persist data in a local SQLite file under the repository `data/` directory, and the file SHALL be excluded from version control.

#### Scenario: Data survives restart
- **WHEN** the API is started, a simulation completes, and the API is restarted with the same data directory
- **THEN** the topology loads from the existing database file without re-creating tables

#### Scenario: Database file is not committed
- **WHEN** `git status` is run after the app has created its database file
- **THEN** the database file is not listed

### Requirement: Optional Postgres honours the URL's SSL setting
When `DATABASE_URL` points to Postgres, the application SHALL use SSL only as specified by the URL's `sslmode`, and SHALL default to requiring SSL when `sslmode` is absent, so hosted Postgres keeps working.

#### Scenario: Local Postgres without SSL
- **WHEN** `DATABASE_URL` is a Postgres URL with `sslmode=disable`
- **THEN** the app connects without SSL and simulation traces are stored without SSL errors

### Requirement: Startup failures are visible
The application SHALL log any failure while preparing the database or seeding at startup, and SHALL NOT silently ignore it.

#### Scenario: Database cannot be prepared
- **WHEN** table creation fails at startup
- **THEN** the log contains an error line naming the failed step
