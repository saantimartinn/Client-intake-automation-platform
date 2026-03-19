# Client Intake Automation Platform

A portfolio-ready example of an automation service that connects Gmail, Notion, Google Drive, and Google Cloud to streamline client intake and onboarding workflows.

This repository is a public, refactored version of a real system originally designed and implemented by me in production.
For confidentiality reasons, the original production codebase cannot be published. This version preserves the core architecture, integration patterns, and engineering decisions without exposing private business logic, credentials, or sensitive data.

---

## FEATURES
### 1. Email → Notion
- Connects to a Gmail inbox via IMAP
- Tracks processed email UIDs
- Filters emails by sender and content rules
- Extracts structured contact data from email bodies
- Creates leads in a Notion database
- Prevents duplicates using the email UID

### 2. Notion → Google Drive
- Fetches clients pending onboarding in Notion
- Creates a structured folder hierarchy in Google Drive
- Copies templates into each client folder
- Renames generated files using client identifiers
- Marks the client as processed in Notion

---

## ARCHITECTURE
```text
app/
  main.py
  config.py
  logging_config.py
  flows/
    email_to_notion.py
    notion_to_drive.py
  services/
    gmail_service.py
    notion_service.py
    drive_services.py
    gcs_service.py
  utils/
    parsers.py
```

  

- Flows orchestrate business logic
- Services encapsulate external integrations
- Utils contain parsing and validation helpers
- Config centralizes runtime configuration and secret loading

The app is designed to run as a stateless HTTP service, which makes it a good fit for Cloud Run.

---

## STACK

- Python
- Flask
- Notion API
- Gmail via IMAP
- Google Drive API
- Google Cloud Storage
- Google Secret Manager
- Docker / Gunicorn

---

## DESIGN HIGHLIGHTS

- Stateless service designed for Cloud Run
- Idempotent processing using email UID tracking
- Separation of concerns (flows vs services vs utils)
- Safe development via DRY_RUN mode
- External integrations isolated behind service layer

## SECRET MANAGEMENT

This repository does not include credentials or private data.

In production, secrets are loaded from Google Secret Manager through the GCP_SECRET_NAME environment variable.

Expected secret structure:
```bash
{
  "notion": {
    "token": "...",
    "database_id": "..."
  },
  "gmail": {
    "email": "...",
    "app_password": "..."
  },
  "config": {
    "remitente": "..."
  },
  "google_drive": {
    "folder_id": "...",
    "plantillas_id": "...",
    "service_account": {}
  }
}
```
---

## ENVIRONMENT VARIABLES

Required for full cloud execution:

GCP_SECRET_NAME=projects/123456/secrets/my-secret/versions/latest

Optional:

DRY_RUN=1
LOG_LEVEL=INFO
GCS_BUCKET_NAME=my-bucket
LOCAL_STATE_DIR=.local_state
IMAP_SERVER=imap.gmail.com
PORT=8080

Notes:
- The healthcheck endpoint works without loading secrets at import time.
- Real integrations still require valid credentials and external service access.

## DRY RUN MODE
### What it does

Skips or simulates certain write operations (e.g. creating records or folders)
Allows testing of control flow and routing logic

### Current limitations
It does not fully mock all integrations

Some flows still require valid configuration (e.g. Gmail credentials or Notion access)

External services may still be contacted for reading data

DRY_RUN should be considered a partial simulation mode, not a full offline environment.

DRY_RUN=1


## RUN LOCALLY

Requirements:
- Python 3.10+

Install:
```bash
pip install -r requirements.txt
```

Start in dry-run mode:
```bash
export DRY_RUN=1
python -m app.main
```
Start with real secrets:
```bash
gcloud auth application-default login
export GCP_SECRET_NAME="projects/.../secrets/.../versions/latest"
export GCS_BUCKET_NAME="your-bucket"
python -m app.main
```
---

## RUN WITH DOCKER
```bash
docker build -t client-intake-automation .
docker run -p 8080:8080 \
  -e PORT=8080 \
  -e DRY_RUN=1 \
  client-intake-automation
```
---

## ENDPOINTS

GET /
POST /run/email-to-notion
POST /run/notion-to-drive
POST /run/all

---

## KNOWN LIMITATIONS

- DRY_RUN is not a full end-to-end simulation
- Some flows require external credentials even in test mode
- Email parsing assumes relatively consistent input format
- Error handling is minimal and not fully standardized
- No automated test suite included
---

## DISCLAIMER

This repository is a technical demonstration / portfolio project.

---

## LICENSE

MIT
