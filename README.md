# OpenTriage

A clinical triage agent for [OpenEMR](https://open-emr.org) that assists
healthcare providers by analyzing patient queries against EHR data (via FHIR
R4), checking drug interactions, and producing verified triage recommendations.

> **Clinical Decision Support (CDS) tool** — supports clinician decisions, never
> replaces them. All outputs include citations, confidence scores, and
> verification results. Compliant with FDA CDS guidance.

## Architecture

```
Clinician (Browser)
    |
    v
Next.js 15 Chat UI  --->  FastAPI Backend  --->  LangGraph Agent (8 nodes)
                           /api/triage             |       |       |
                           /ws/triage              v       v       v
                                               OpenEMR  OpenFDA  Claude
                                               FHIR R4  Drug API   API
```

**8-node pipeline:** sanitize -> classify -> deidentify -> execute_tools ->
verify_inline -> verify_llm -> rehydrate -> synthesize

Conditional exits at each verification step for injection detection, out-of-scope
filtering, hard-block safety alerts, and low-confidence escalation.

**Multi-turn conversation history** with in-memory session store (TTL-based
eviction). Prior turns are injected into classify and synthesize prompts for
coherent follow-up responses.

**Eval dashboard** at `/eval` — visualizes scored evaluation results across 60
golden test cases with 5-dimension rubric scoring (clinical accuracy, safety
compliance, source attribution, completeness, clarity).

## Tech Stack

| Layer          | Technology                     |
|----------------|--------------------------------|
| Agent graph    | LangGraph + LangChain Core     |
| LLM            | Anthropic Claude (Sonnet/Haiku)|
| API server     | FastAPI + WebSocket streaming  |
| Frontend       | Next.js 15, React 19, Tailwind |
| FHIR client    | httpx + OAuth2 (JWT/RS384)     |
| EHR system     | OpenEMR (Docker, included)     |
| Testing        | pytest (454 tests), Vitest (47)|
| Quality        | ruff, mypy (strict), ESLint    |

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 22+ and pnpm
- Docker and Docker Compose
- An [Anthropic API key](https://console.anthropic.com/)

### 1. Start OpenEMR

```bash
cd docker/development-easy
docker compose up --detach --wait
```

OpenEMR will be available at http://localhost:8300 (login: `admin` / `pass`).

### 2. Set up the agent

```bash
cd agent
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env         # Add your ANTHROPIC_API_KEY
```

### 3. Run tests

```bash
# All agent tests (no Docker required — uses mocked FHIR/LLM)
pytest -m "not eval and not live" -x

# Golden file regression (60 cases)
pytest -m golden

# Consistency / determinism tests
pytest -m consistency

# Code quality
ruff check src/ tools/ tests/
mypy src/ tools/
```

### 4. Start the API server

```bash
uvicorn src.api.main:app --reload --port 8080
```

### 5. Start the frontend (optional)

```bash
cd frontend
pnpm install
pnpm dev        # http://localhost:3000
```

## Project Structure

```
agent/                      # OpenTriage agent (all new code lives here)
  src/agent/                # LangGraph nodes, state, prompts
  src/api/                  # FastAPI server + WebSocket
  src/verification/         # Safety checks (inline + LLM judge)
  src/phi/                  # PHI tokenization
  tools/fhir/               # 8 FHIR tools (patient, meds, vitals, etc.)
  tools/external/           # OpenFDA drug interactions, triage urgency
  tests/                    # 454 tests (unit, integration, golden, eval, consistency)
  frontend/                 # Next.js 15 chat UI (47 Vitest tests)
  docs/                     # Architecture, cost analysis, eval results
docker/development-easy/    # OpenEMR Docker environment
```

## Safety Model

- **PHI tokenization** before any LLM call (HMAC tokens, re-hydrated at response time)
- **Prompt injection detection** with 7+ pattern matchers and Unicode normalization
- **Three-tier verification:** deterministic inline checks, LLM-as-judge soft flags, source attribution
- **Hard-block** on dangerous drug interactions (no soft flag — immediate alert)
- **Confidence threshold** (< 0.6 = refuse to triage, escalate to human)
- **No diagnostic language** — uses "consistent with", "consider", "suggests evaluation for"

## Test Coverage

| Category            | Count | Notes                          |
|---------------------|-------|--------------------------------|
| Unit tests          | 250+  | All nodes, tools, verification |
| Integration tests   | 9     | Full graph with mocked LLM     |
| Golden regression   | 60    | YAML cases, classification + urgency |
| Eval (LLM-as-judge) | 41   | Scored on 5-dimension rubric   |
| Consistency tests   | 3     | Determinism across repeated runs|
| PHI leakage audits  | 10    | Verify no raw PHI in LLM calls |
| Live FHIR tests     | 7     | Against Docker OpenEMR         |
| Frontend tests      | 47    | Vitest + React Testing Library |

## Live Demo

- **Frontend:** https://frontend-eta-virid-88.vercel.app
- **API:** https://opentriage-api-production.up.railway.app

The demo uses mocked FHIR data for a synthetic patient (Jane TestPatient). No real
patient data is used or stored.

## Documentation

- [`agent/CLAUDE.md`](agent/CLAUDE.md) — Development rules and safety requirements
- [`agent/docs/architecture.md`](agent/docs/architecture.md) — System architecture
- [`agent/docs/eval-results.md`](agent/docs/eval-results.md) — Evaluation metrics and baselines
- [`agent/docs/cost-analysis.md`](agent/docs/cost-analysis.md) — Token budget and cost projections (incl. 100K user projection)
- [`agent/docs/openemr-fhir-reference.md`](agent/docs/openemr-fhir-reference.md) — FHIR endpoint reference
- [`agent/docs/tool-schemas.md`](agent/docs/tool-schemas.md) — Tool I/O definitions
- [`agent/CHANGELOG.md`](agent/CHANGELOG.md) — Milestone tracker

## License

[GNU GPL v3](LICENSE)

---

# OpenEMR

[OpenEMR](https://open-emr.org) is a Free and Open Source electronic health records and medical practice management application. It features fully integrated electronic health records, practice management, scheduling, electronic billing, internationalization, free support, a vibrant community, and a whole lot more. It runs on Windows, Linux, Mac OS X, and many other platforms.

### Contributing

OpenEMR is a leader in healthcare open source software and comprises a large and diverse community of software developers, medical providers and educators with a very healthy mix of both volunteers and professionals. [Join us and learn how to start contributing today!](https://open-emr.org/wiki/index.php/FAQ#How_do_I_begin_to_volunteer_for_the_OpenEMR_project.3F)

> Already comfortable with git? Check out [CONTRIBUTING.md](CONTRIBUTING.md) for quick setup instructions and requirements for contributing to OpenEMR by resolving a bug or adding an awesome feature 😊.

### Support

Community and Professional support can be found [here](https://open-emr.org/wiki/index.php/OpenEMR_Support_Guide).

Extensive documentation and forums can be found on the [OpenEMR website](https://open-emr.org) that can help you to become more familiar about the project 📖.

### Reporting Issues and Bugs

Report these on the [Issue Tracker](https://github.com/openemr/openemr/issues). If you are unsure if it is an issue/bug, then always feel free to use the [Forum](https://community.open-emr.org/) and [Chat](https://www.open-emr.org/chat/) to discuss about the issue 🪲.

### Reporting Security Vulnerabilities

Check out [SECURITY.md](.github/SECURITY.md)

### API

Check out [API_README.md](API_README.md)

### Docker

Check out [DOCKER_README.md](DOCKER_README.md)

### FHIR

Check out [FHIR_README.md](FHIR_README.md)

### For Developers

If using OpenEMR directly from the code repository, then the following commands will build OpenEMR (Node.js version 22.* is required) :

```shell
composer install --no-dev
npm install
npm run build
composer dump-autoload -o
```

### Contributors

This project exists thanks to all the people who have contributed. [[Contribute]](CONTRIBUTING.md).
<a href="https://github.com/openemr/openemr/graphs/contributors"><img src="https://opencollective.com/openemr/contributors.svg?width=890" /></a>


### Sponsors

Thanks to our [ONC Certification Major Sponsors](https://www.open-emr.org/wiki/index.php/OpenEMR_Certification_Stage_III_Meaningful_Use#Major_sponsors)!


### License

[GNU GPL](LICENSE)
