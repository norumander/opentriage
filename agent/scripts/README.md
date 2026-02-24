# Scripts

## Prerequisites

- OpenEMR Docker instance running:
  ```bash
  cd docker/development-easy
  docker compose up -d
  ```
- Python venv activated with dependencies installed

## Setup Steps

### 1. Generate Keys & Register Client

```bash
cd agent
python -m scripts.bootstrap_fhir
```

This will:
- Generate RSA 4096-bit key pair in `keys/`
- Register an OAuth2 client with OpenEMR
- Print `.env` values and SQL enablement command

### 2. Enable the Client

OpenEMR disables newly registered clients by default. Enable it:

```bash
cd docker/development-easy
docker compose exec mysql mysql -u openemr -popenemr openemr -e \
  "UPDATE oauth_clients SET is_enabled=1 WHERE client_name='OpenTriage Agent';"
```

### 3. Update .env

Copy the output from step 1 into your `agent/.env` file.

### 4. Seed Test Data

```bash
python -m scripts.seed_test_data
```

Creates a test patient (Jane Marie TestPatient) with:
- 2 conditions (Type 2 diabetes, essential hypertension)
- 1 allergy (Penicillin, high criticality)
- 2 medications (Metformin 500mg, Lisinopril 10mg)
- 3 vital signs (BP 138/88, HR 78)

### 5. Verify

```bash
pytest -m live
```
