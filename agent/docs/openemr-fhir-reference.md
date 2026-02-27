# OpenEMR FHIR R4 Reference

Quick reference for OpenTriage tool development. Derived from the OpenEMR
codebase (`src/RestControllers/FHIR/`, `src/Services/FHIR/`).

## Base URL

```
# Local development (Docker)
http://localhost:8300/apis/default/fhir

# Production
https://<host>/apis/<site-id>/fhir
```

The `<site-id>` is typically `default` for single-site installations.

## OAuth2 Authentication

### 1. Register a Client

```bash
curl -X POST http://localhost:8300/oauth2/default/registration \
  -H "Content-Type: application/json" \
  -d '{
    "application_type": "private",
    "redirect_uris": ["http://localhost:8080/callback"],
    "client_name": "OpenTriage Agent",
    "token_endpoint_auth_method": "client_secret_post",
    "contacts": ["dev@opentriage.local"],
    "scope": "openid fhirUser patient/*.read"
  }'
```

Response includes `client_id` and `client_secret`.

### 2. Get Access Token (Client Credentials)

```bash
curl -X POST http://localhost:8300/oauth2/default/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials\
&client_id=YOUR_CLIENT_ID\
&client_secret=YOUR_CLIENT_SECRET\
&scope=openid fhirUser patient/*.read"
```

Response:
```json
{
  "access_token": "eyJ...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "openid fhirUser patient/Patient.rs patient/Condition.rs ..."
}
```

### 3. Use Token in FHIR Requests

```bash
curl http://localhost:8300/apis/default/fhir/Patient \
  -H "Authorization: Bearer eyJ..."
```

### Token Refresh

Tokens expire in 3600 seconds (1 hour). Refresh before expiry:

```bash
curl -X POST http://localhost:8300/oauth2/default/token \
  -d "grant_type=refresh_token&refresh_token=REFRESH_TOKEN\
&client_id=YOUR_CLIENT_ID&client_secret=YOUR_CLIENT_SECRET"
```

## Resource Endpoints

### Triage-Critical Resources

| Resource             | Endpoint                        | Key Search Params                     |
|----------------------|---------------------------------|---------------------------------------|
| Patient              | `GET /fhir/Patient`             | `_id`, `name`, `birthdate`, `gender`  |
| Patient (by UUID)    | `GET /fhir/Patient/{uuid}`      | —                                     |
| Condition            | `GET /fhir/Condition`           | `patient`, `clinical-status`, `code`  |
| AllergyIntolerance   | `GET /fhir/AllergyIntolerance`  | `patient`                             |
| MedicationRequest    | `GET /fhir/MedicationRequest`   | `patient`, `status`, `intent`         |
| Observation          | `GET /fhir/Observation`         | `patient`, `category`, `code`, `date` |
| Encounter            | `GET /fhir/Encounter`           | `patient`, `date`, `_sort`            |

### Additional Resources

| Resource             | Endpoint                        | Key Search Params                     |
|----------------------|---------------------------------|---------------------------------------|
| Procedure            | `GET /fhir/Procedure`           | `patient`, `date`, `code`             |
| Immunization         | `GET /fhir/Immunization`        | `patient`                             |
| DiagnosticReport     | `GET /fhir/DiagnosticReport`    | `patient`, `category`, `code`         |
| CarePlan             | `GET /fhir/CarePlan`            | `patient`, `category`, `status`       |
| DocumentReference    | `GET /fhir/DocumentReference`   | `patient`, `category`, `type`         |
| Practitioner         | `GET /fhir/Practitioner`        | `_id`, `name`                         |

### Pagination

All search endpoints support:
- `_count=N` — limit results per page (default varies)
- `_offset=N` — skip N results
- `_sort=field` — sort by field (prefix `-` for descending)

### Common Patterns

```bash
# Active conditions for a patient
GET /fhir/Condition?patient={uuid}&clinical-status=active

# Active medications
GET /fhir/MedicationRequest?patient={uuid}&status=active

# Recent vital signs (last 5)
GET /fhir/Observation?patient={uuid}&category=vital-signs&_sort=-date&_count=5

# Specific vital by LOINC code
GET /fhir/Observation?patient={uuid}&code=8480-6&_sort=-date&_count=1

# All allergies (active and inactive)
GET /fhir/AllergyIntolerance?patient={uuid}
```

## Required Scopes for OpenTriage

Minimum scopes needed for triage functionality:

```
openid
fhirUser
patient/Patient.rs
patient/Condition.rs
patient/AllergyIntolerance.rs
patient/MedicationRequest.rs
patient/Observation.rs
patient/Encounter.rs
```

Scope format: `<context>/<Resource>.<permissions>`
- `r` = read, `s` = search, `c` = create, `u` = update, `d` = delete

## LOINC Codes for Vitals

| Vital                 | LOINC    | Unit        |
|-----------------------|----------|-------------|
| Systolic BP           | 8480-6   | mmHg        |
| Diastolic BP          | 8462-4   | mmHg        |
| Heart rate            | 8867-4   | /min        |
| Respiratory rate      | 9279-1   | /min        |
| Body temperature      | 8310-5   | Cel or degF |
| Oxygen saturation     | 2708-6   | %           |
| Body weight           | 29463-7  | kg          |
| Body height           | 8302-2   | cm          |
| BMI                   | 39156-5  | kg/m2       |

## Dev Setup Checklist

1. Start OpenEMR Docker: `cd docker/development-easy && docker compose up -d`
2. Login at http://localhost:8300/ with `admin`/`pass`
3. Enable FHIR API: Administration → Globals → Connectors → Enable FHIR
4. Register OAuth2 client (see curl above)
5. Save `client_id` and `client_secret` to `agent/.env`
6. Test connection: `curl http://localhost:8300/apis/default/fhir/metadata`
7. Verify capability statement returns FHIR R4 (4.0.1)

## FHIR Response Format

All responses follow FHIR R4 Bundle format:

```json
{
  "resourceType": "Bundle",
  "type": "searchset",
  "total": 2,
  "entry": [
    {
      "resource": {
        "resourceType": "Patient",
        "id": "946da617-...",
        "name": [{"family": "Smith", "given": ["John"]}],
        "birthDate": "1985-03-15",
        "gender": "male"
      }
    }
  ]
}
```

Single resource requests return the resource directly (not wrapped in Bundle).

## Running with Real OpenEMR Data

By default the deployed backend uses `USE_MOCK_FHIR=true`, which returns
synthetic FHIR fixtures for a single demo patient. To switch to a live
OpenEMR instance:

### Prerequisites

- OpenEMR instance accessible over the network (local Docker, VPS, or cloud)
- FHIR API enabled in OpenEMR (Administration → Globals → Connectors)
- Network path from the backend (Railway / localhost) to the OpenEMR host

### Step-by-Step

```bash
# 1. Start OpenEMR (skip if already running)
cd docker/development-easy && docker compose up -d --wait

# 2. Register an OAuth2 client and generate RSA keys
cd agent
python -m scripts.bootstrap_fhir --base-url http://localhost:8300

# 3. Enable the client in the database (required — new clients are disabled)
#    The bootstrap script prints the exact SQL command, e.g.:
docker compose exec mysql mariadb -u openemr -popenemr openemr \
  -e "UPDATE oauth_clients SET is_enabled=1 WHERE client_name='OpenTriage Agent';"

# 4. Seed test data (creates Jane TestPatient with conditions, meds, vitals)
python -m scripts.seed_test_data --base-url http://localhost:8300

# 5. Copy the patient UUID from the seed output and update .env:
#    FHIR_BASE_URL=https://localhost:9300/apis/default/fhir
#    FHIR_CLIENT_ID=<from bootstrap output>
#    FHIR_PRIVATE_KEY_PATH=keys/private.pem
#    FHIR_TOKEN_URL=https://localhost:9300/oauth2/default/token
#    FHIR_VERIFY_TLS=false
#    USE_MOCK_FHIR=false

# 6. Verify the connection
curl -k https://localhost:9300/apis/default/fhir/metadata | python -m json.tool | head -5

# 7. Start the backend
uvicorn src.api.main:app --reload --port 8080
```

### For Production / Railway Deployment

If the OpenEMR instance is publicly accessible (e.g., `https://emr.example.com`):

1. Set these environment variables in the Railway dashboard:
   - `FHIR_BASE_URL=https://emr.example.com/apis/default/fhir`
   - `FHIR_CLIENT_ID=<your client id>`
   - `FHIR_PRIVATE_KEY_PATH` — or upload the private key and set the path
   - `FHIR_TOKEN_URL=https://emr.example.com/oauth2/default/token`
   - `FHIR_VERIFY_TLS=true`
   - `USE_MOCK_FHIR=false`
2. Update `SamplePatients.tsx` patient IDs to match real patient UUIDs
3. Redeploy

If OpenEMR runs on localhost, you need a tunnel (e.g., ngrok, Cloudflare Tunnel)
or deploy OpenEMR to a cloud host.

### Frontend Patient IDs

The sample patients in `frontend/src/components/patient/SamplePatients.tsx`
have hardcoded UUIDs. When using real OpenEMR, replace them with actual
patient UUIDs from the FHIR server:

```bash
# List patients in OpenEMR
curl -k -H "Authorization: Bearer <token>" \
  https://localhost:9300/apis/default/fhir/Patient?_count=10
```

### What the Seed Script Creates

`scripts/seed_test_data.py` creates one patient (Jane TestPatient) with:

| Resource            | Details                                             |
|---------------------|-----------------------------------------------------|
| Patient             | Jane Marie TestPatient, 47F, Anytown MA, MRN-100001 |
| Condition (×2)      | Type 2 diabetes mellitus, Essential hypertension     |
| AllergyIntolerance  | Penicillin — high criticality, anaphylaxis history   |
| MedicationRequest (×2) | Metformin 500mg BID, Lisinopril 10mg QD           |
| Observation (×3)    | BP 138/88 mmHg, HR 78/min                           |

The other four demo patients (Emily Park, Robert Chen, Maria Santos,
David Okafor) are frontend-only labels — the mock backend returns the
same Jane TestPatient data regardless of which patient UUID is sent.
To use all five patients with real data, you'd need to create them in
OpenEMR and extend `seed_test_data.py`.

## Key Implementation Notes

- OpenEMR uses UUIDs for all FHIR resource IDs
- The FHIR server implements US Core 8.0 profiles
- SMART on FHIR v2.2.0 with granular scopes
- Observation categories use standard HL7 CodeSystem URIs
- TLS verification can be toggled via `FHIR_VERIFY_TLS` env var for local dev
- Token endpoint auth uses `client_secret_post` method
