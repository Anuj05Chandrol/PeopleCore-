# PeopleCore technical walkthrough

## PeopleCore, from setup to recovery

This is a technical walkthrough of PeopleCore, an employee lifecycle, attendance, leave, and payroll platform. We will start with the Windows workspace and finish with the verified build, recovery drills, and evidence. The system runs locally with synthetic employee records and five access roles. The browser screens in this walkthrough come from the running application.

- Windows workspace and local Docker
- Next.js, Express, FastAPI
- PostgreSQL, Redis and BullMQ

## 01 · Windows setup and configuration

The project lives inside the Windows workspace. PowerShell handles setup, startup, shutdown, tests, migrations, backups, and evidence capture. Node dependencies live in each application's node modules folder. Python packages live in the dot venv virtual environment. Playwright's Chromium runtime lives under dot tools. Configuration comes from environment variables. Setup generates local secrets in a dot env file. The native stack uses local Node and Python processes. The containerized stack uses Docker Compose.

- setup.ps1 → dependencies and migrations
- .venv, node_modules, .tools and .data
- Native PowerShell or Docker Compose

## 02 · Service architecture

The browser talks to a Next.js application. Its rewrites pass application API requests to Express. Express makes authorization and workflow decisions and uses PostgreSQL for authoritative records. It calls separate Fast API services for payroll calculations and workforce statistics. Those services receive inputs for computation. Redis hosts the background queue, while PostgreSQL records which integration events need processing. This lets the application recover pending work when a worker restarts.

- Browser → Next.js → Express
- Express → PostgreSQL and Python services
- BullMQ worker ↔ Redis and PostgreSQL

## 03 · Next.js and React

The frontend uses the Next.js App Router, React, and TypeScript. Tailwind CSS and project styles define layout, spacing, responsive behavior, and focus states. Lucide provides interface icons. TanStack Query loads API data and refreshes relevant views after mutations. React Hook Form and Zod validate the sign-in form. Entity views show data from PostgreSQL through the API, with loading, empty, and error states. Navigation adapts to the signed-in role, including the administrator's audit view.

- Next.js App Router and React
- TypeScript, Tailwind CSS and Lucide
- TanStack Query, React Hook Form and Zod

## 04 · Express API and access control

The business API uses Node, Express, and TypeScript. Routes are grouped by domain, such as employees, attendance, leave, payroll, and reviews. Zod checks inputs. The API returns a consistent success or error shape with a request identifier for tracing failures. The directory supports pagination, filtering, and sorting. The project includes a generated Express Open API inventory, offline Swagger UI, and a Postman collection with a local environment template. Each Fast API service publishes its own Open API documentation.

- Express REST API under /api/v1
- Zod validation and request IDs
- Swagger UI, OpenAPI and Postman

## 05 · Authentication and authorization

Credentials are stored as salted scrypt hashes. Sign-in creates a revocable database session and returns a time-limited J W T access token. Refresh tokens rotate atomically. The API checks active session state and role before serving a protected resource. Employees access their own records. Managers see authorized reports. H R officers oversee employee workflows. Payroll specialists have payroll permissions. Administrators have explicit audit and account permissions. Resource ownership is checked on the server. Helmet supplies security headers, and failed credential requests are rate limited.

- JWT access tokens and rotating refresh tokens
- scrypt password hashing, Helmet and rate limits
- Five roles and resource-level permissions

## 06 · PostgreSQL and migrations

PostgreSQL stores employee profiles, organization structure, accounts, shifts, attendance, leave balances, payroll snapshots, documents, reviews, audit events, and integration records. Express uses the node Postgres driver with parameterized queries and explicit transactions. Versioned SQL migrations protect the schema with foreign keys, checks, targeted indexes, and uniqueness rules. PostgreSQL exclusion constraints detect overlapping leave and conflicting shifts. Migration ownership and runtime access are separate. The runtime role can perform application operations without table creation or edits to audit history.

- Nine versioned SQL migrations
- node-postgres and parameterized queries
- Foreign keys, checks, indexes and transactions

## 07 · Employee lifecycle

H R can create employee records and inspect reporting relationships. Onboarding uses a persisted checklist followed by verification and an employment status transition. Offboarding has staged authorization, exit tasks, and an effective date. Employee documents are validated at upload and retrieved through authorized routes. Performance workflows track goals, self-assessment, manager feedback, ratings, and final review. Mutations that affect important records generate audit events.

- Directory and reporting relationships
- Onboarding and offboarding checklists
- Documents, performance goals and reviews

## 08 · Shifts, attendance and corrections

Shift templates store a time zone and a local start and end. An overnight assignment ends on the following calendar day. PostgreSQL stores the effective timestamps. Scheduling detects overlaps and records future changes in shift history. Employees record their own punches. Attendance summaries highlight missed punches, lateness, and completed scheduled work. A correction request records proposed times and a reason. An authorized manager or H R reviewer decides the request before the underlying attendance record changes.

- Time-zone-aware schedules and overnight shifts
- Clock-in, clock-out and missing-punch summaries
- Manager-authorized corrections and shift history

## 09 · Leave and transactional approval

An employee submits a leave request with dates and a reason. The API calculates working days, skipping weekends and holidays according to the demo rules. Requests move through the manager and H R stages where required. PostgreSQL rejects overlapping active requests. Approval locks the request and debits the balance in the same transaction. Cancelling approved paid leave restores the balance. The tests exercise competing requests and approvals. A regression fix serializes submissions for the same employee before they reach the overlap check.

- Employee → Manager → HR
- Working days, holidays and leave balances
- Overlap checks, cancellation and refunds

## 10 · Python payroll engine

Payroll uses Python, Fast API, and Pydantic. The calculation engine uses Decimal for money, including basic pay, allowances, bonuses, overtime, deductions, unpaid leave, and the configured demonstration tax rate. It rounds each line half up to two decimal places and returns decimal strings. Preparation records effective salary settings, payable days, overtime, unpaid leave, and later corrections as employee input snapshots. The current demo chooses the salary revision effective at period end.

- Python, FastAPI, Pydantic and Decimal
- Effective-dated salary components
- Explicit half-up rounding to two places

## 11 · Payroll approval, execution and replay

A payroll specialist prepares a pay period. A different authorized account approves it. Execution sends the frozen inputs to the Python calculator. A conditional state transition commits the results in one PostgreSQL transaction. A concurrent retry replays the completed ledger. If the calculator is unavailable, the run stays approved with zero results, ready to retry. Corrections can be approved for a later period. PDF Kit generates downloadable payslips. A reconciled CSV is available as a mock export with no actual banking connection.

- Prepare → Approve → Execute
- Period and employee uniqueness in PostgreSQL
- PDFKit payslips and reconciled mock CSV

## 12 · Workforce analytics

Express queries a scoped PostgreSQL snapshot for workforce facts. The analytics Fast API service calculates transparent ratios, including attendance and leave utilization. Date ranges and an API department filter constrain the inputs. The reporting dashboard uses Recharts for monthly hiring and exit trends. The service handles an empty denominator explicitly and has separate correctness tests and a calculation benchmark.

- PostgreSQL aggregates and FastAPI ratios
- Headcount, attendance, leave and trends
- Recharts on the reporting dashboard

## 13 · Redis, BullMQ and mock integrations

When certain business actions are recorded, the database writes a corresponding integration event to an outbox. A dispatcher sends it to Bull M Q, which uses Redis. Each job has a stable identifier and retries with exponential backoff. Successful processing records a mock email or calendar preview with a unique delivery key. Failed jobs stay visible for administrator recovery. In the recorded test, four attempts failed. A corrected fixture and one authorized retry produced exactly one preview per channel.

- Transactional outbox in PostgreSQL
- Redis, BullMQ and exponential retry
- Idempotent mock email and calendar previews

## 14 · Docker, HTTPS and encrypted backup

Docker Compose runs the web application, Express, both Python services, PostgreSQL, Redis, and the worker. Health checks and a migration job establish startup order. A local Nginx reverse proxy demonstrates H T T P S with a project certificate. The private networking overlay removes direct host ports for internal services. The backup script encrypts a database export using authenticated A E S two fifty six G C M. Restore checks archive integrity and imports into a separate database. The verified restore contained thirty employee records.

- Dockerfiles and Compose health checks
- Nginx reverse proxy and local certificate
- AES-256-GCM backups and isolated restore

## 15 · Testing, governance and evidence

Supertest exercises Express and real PostgreSQL. Pytest and H T T P X test payroll and analytics. Vitest and React Testing Library check frontend components. Playwright runs real Chromium workflows and records screenshots and demonstrations. TypeScript checks, E S Lint, Ruff, and the Next.js production build are included. Dependency advisory checks ran with npm. The final local run passed thirty seven automated tests. Git governance was demonstrated in a local repository. The GitHub Actions definition records the intended quality and review gates.

- Supertest, pytest, HTTPX, Vitest and Playwright
- ESLint, Ruff and TypeScript checks
- Local Git and GitHub Actions definition

## 16 · What the evidence establishes

The evidence index connects the fifteen assessment areas to real screenshots, recordings, API responses, database captures, and incident reports. The strongest capstone evidence is the payroll outage and concurrent retry test, alongside the authorized payslip and reconciled mock export. The status document records remaining acceptance items, including broader daylight saving test coverage, recurring roster generation, and more detailed Express response schemas. The complete walkthrough and transcript stay inside the local PeopleCore workspace.

- 37 passing automated tests
- 27 browser screenshots and 4 recordings
- Traceability and open acceptance items
