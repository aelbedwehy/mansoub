# Spec Delta: operator-access

## Purpose
Defines who can reach operator and admin functions in Mansoub and how admin accounts come to exist, so a public demo exposes no known credentials.

## ADDED Requirements

### Requirement: No admin account with a default password
The application SHALL create an admin account at startup only when `ADMIN_PASSWORD` is set, and SHALL NOT create any account with a built-in default password.

#### Scenario: Password not configured
- **WHEN** the API starts on an empty database without `ADMIN_PASSWORD`
- **THEN** no user exists and logging in as `admin` / `weatherfall` fails with 401

#### Scenario: Password configured
- **WHEN** the API starts on an empty database with `ADMIN_PASSWORD` set
- **THEN** an admin user named `ADMIN_USERNAME` (default `admin`) can log in with that password

### Requirement: Admin data operations require an admin session
Creating, updating or deleting nodes and edges and the OSM search SHALL require an authenticated admin, and anonymous requests SHALL be rejected with 401 or 403.

#### Scenario: Anonymous node creation
- **WHEN** an anonymous client calls `POST /api/v1/nodes`
- **THEN** the response status is 401 or 403 and no node is created

### Requirement: Command Center shows no sign-in entry
The Command Center page SHALL NOT display a Sign In link or admin entry point for the hackathon demo. The login and admin routes MAY remain reachable by direct URL.

#### Scenario: Visitor opens the Command Center
- **WHEN** a visitor loads `/`
- **THEN** no visible element links to `/login` or `/admin`
