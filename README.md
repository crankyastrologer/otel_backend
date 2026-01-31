

# Custom Observability Backend (OTel + Tempo)

A high-performance, multi-tenant tracing backend built with **FastAPI**, **Grafana Tempo**, and **MinIO**. This project serves as a scalable Control Plane for ingesting OpenTelemetry (OTLP) traces, enforcing rate limits, and managing tenant isolation.

## 🚀 Features

* **Standardized Ingestion:** Native support for OpenTelemetry Protocol (OTLP/HTTP Protobuf).
* **Multi-Tenancy:** Strict data isolation using `X-Scope-OrgID`. Customer A cannot query Customer B's data.
* **Smart Gateway:** FastAPI-based proxy that handles Authentication and Rate Limiting *before* data hits the trace engine.
* **Scalable Storage:** Uses **Grafana Tempo** with an S3-compatible backend (**MinIO**) for massive, cheap long-term storage.
* **Operational Control:** Redis-backed sliding window rate limiting per organization.

## 🏗 Architecture

The system is split into a **Control Plane** (Auth/Policy) and a **Data Plane** (Storage/Ingestion).

| Component | Tech Stack | Role |
| --- | --- | --- |
| **Gateway** | FastAPI (Python) | Authentication, Rate Limiting, Proxying streams to Tempo. |
| **Database** | SQLite + SQLModel | Stores Users, API Keys, and Organization tiers. |
| **Cache** | Redis | High-speed counter for rate limits (`INCR org:limit`). |
| **Trace Engine** | Grafana Tempo | Parses OTLP, buffers spans, and manages lifecycle. |
| **Storage** | MinIO | S3-compatible object storage for trace blocks (Parquet). |

---

## 🛠️ Prerequisites

* **Docker & Docker Compose** (For infrastructure)
* **Python 3.10+** (For the Gateway)

## ⚡ Quick Start

### 1. Start Infrastructure (Data Plane)

Spin up MinIO, Redis, and Tempo. This also runs an init container to create the `tempo-traces` bucket automatically.

```bash
docker-compose up -d

```

*Verify:* Check if MinIO is running at `http://localhost:9001` (User/Pass: `minioadmin`).

### 2. Setup Control Plane (Gateway)

Install dependencies and initialize the SQLite database.

```bash
# Install Python deps
pip install -r requirements.txt

# Seed the DB with a test user & API key
python init_db.py

```

*Output:* You should see a success message with an API Key (e.g., `sk_test_12345`).

### 3. Run the Gateway

Start the FastAPI server. This opens the ingestion port at `:8000`.

```bash
python main.py

```

---

## 📡 Sending Traces (Testing)

You can test the pipeline using the included Python script, which simulates a microservice sending OTel traces.

1. Open a new terminal.
2. Run the test client:

```bash
python test_client.py

```

**What happens:**

1. Script generates a trace (`payment-service`).
2. Sends it to `http://localhost:8000/v1/traces`.
3. **Gateway** checks `x-api-key` against SQLite.
4. **Gateway** checks Redis for rate limits.
5. **Gateway** injects `X-Scope-OrgID: org_test_123` and proxies to Tempo.
6. **Tempo** writes the data to MinIO under the `org_test_123/` folder.

---

## 📊 Viewing Traces (Grafana)

We include a pre-configured Grafana instance for internal debugging.

1. Open **[http://localhost:3000](https://www.google.com/search?q=http://localhost:3000)**.
2. Navigate to **Explore** (Compass icon).
3. Select **Tempo** from the datasource dropdown.
4. Click **"Search"** -> **"Run Query"**.

*Note: The Grafana datasource is pre-configured in `config/datasources.yaml` to inject the `X-Scope-OrgID` header automatically, allowing you to view the test tenant's data.*

---

## 📂 Project Structure

```text
.
├── config/
│   ├── tempo.yaml           # Tempo config (S3 backend, Multi-tenancy ON)
│   └── datasources.yaml     # Grafana config (Pre-wired to Tempo)
├── docker-compose.yml       # Infra orchestration (Tempo, MinIO, Redis)
├── main.py                  # The FastAPI Gateway (Entry point)
├── models.py                # SQLModel database schemas
├── database.py              # DB connection logic
├── init_db.py               # Seeding script for test data
├── test_client.py           # OTel Python script for generating load
└── requirements.txt         # Python dependencies

```

## ⚙️ Configuration

### Tempo Configuration (`config/tempo.yaml`)

* **`multitenancy_enabled: true`**: Crucial setting. Forces Tempo to require the `X-Scope-OrgID` header.
* **`block_retention: 336h`**: Data is kept for 14 days before being deleted by the Compactor.

### Gateway Configuration (`config.py`)

* **`REDIS_URL`**: Pointer to the rate limit cache.
* **`TEMPO_INGEST_URL`**: Where to proxy valid requests (internal Docker URL).

## 🛡️ Security Note

* **API Keys**: Stored in SQLite. In production, these should be hashed.
* **Tenant Isolation**: The Gateway is the **only** component allowed to write the `X-Scope-OrgID` header. Never expose Tempo directly to the public internet.

## 🤝 Contributing

1. Fork the repo.
2. Create a feature branch (`git checkout -b feature/amazing-feature`).
3. Commit your changes.
4. Push to the branch.
5. Open a Pull Request.