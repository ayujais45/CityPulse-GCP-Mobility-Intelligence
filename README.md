# CityPulse – GCP Mobility Intelligence Platform

## Real-Time Mobility Intelligence and BigQuery Analytics

## 1. Project Overview

CityPulse is a mobility intelligence and data engineering platform designed to process large-scale transportation data and generate meaningful mobility analytics.

The platform focuses on processing trip records, GPS events, streaming mobility events, payment transactions, vehicle information, and driver information.

It follows a layered data engineering architecture consisting of Raw, Refined, and Mart layers, with data validation, lifecycle reconstruction, analytics, auditing, governance, and failure-recovery capabilities.

The project is developed as part of the **Day 09 – GCP Data Engineering Hackathon**.

## 2. Project Objectives

- Build a structured mobility data ingestion pipeline.
- Process streaming mobility events.
- Implement data contracts and data quality checks.
- Design a BigQuery analytical warehouse.
- Reconstruct trip lifecycles from event records.
- Implement payment reconciliation.
- Generate mobility and operational analytics.
- Apply data governance and access-control principles.
- Test failure recovery and pipeline reliability.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data engineering and processing |
| Google Cloud Storage | Cloud data landing and storage |
| Google Cloud Pub/Sub | Event streaming |
| Google BigQuery | Cloud data warehouse and analytics |
| DuckDB | Local analytical warehouse and development |
| Pandas | Data manipulation |
| SQL | Transformations, validation, and analytics |
| PyArrow | Columnar data processing and Parquet support |
| Git and GitHub | Version control and collaboration |

**Implementation note:** The current local warehouse uses DuckDB. BigQuery SQL files provide cloud deployment templates. Actual GCP deployment should only be considered complete after execution and verification in the Google Cloud project.

## 4. Project Architecture

The platform follows a layered data processing architecture.

```text
                 CITYPULSE MOBILITY PLATFORM
                            |
                            v
                 DATA INGESTION LAYER
                  Cloud Storage / Pub/Sub
                            |
                            v
                    RAW DATA LAYER
                 Source mobility events
                            |
                            v
                  REFINED DATA LAYER
              Cleaning / Validation / Dedup
                            |
                            v
                  PROCESSING LAYER
             Lifecycle / Payment / CDC logic
                            |
                            v
                    MART DATA LAYER
              Analytics-ready business data
                            |
                            v
                  BIGQUERY ANALYTICS
             Mobility and operational insights
                            |
                            v
                 GOVERNANCE AND AUDIT
              Monitoring / IAM / Recovery
```

## 5. Project Missions and Responsibilities

| Mission | Description | Assigned Member |
|---|---|---|
| Mission A | Cloud Storage Landing and Data Contracts | Jangam Pallavi |
| Mission B | Pub/Sub Streaming and Event-Time Processing | Jangam Pallavi |
| Mission C | BigQuery Warehouse Design | Ayushi Jaiswal |
| Mission D | Event and Trip Lifecycle Processing | Ayushi Jaiswal |
| Mission E | Payment Reconciliation and Data Quality | Chalamsetty Nivas Krishna |
| Mission F | BigQuery Analytics | Chalamsetty Nivas Krishna |
| Mission G | Data Governance, IAM, and Cost Management | Duttala Navadeep Reddy |

### Additional responsibilities

Koushik is responsible for:
- Mandatory failure-injection and recovery drill.
- Advanced technical extensions.

## 6. Data Architecture

### Raw Layer

Stores incoming source data before transformation.

Expected datasets include:
- Trips
- GPS events
- Payments
- Vehicles
- Drivers
- Service incidents
- Streaming events

### Refined Layer

Contains cleaned, validated, deduplicated, and standardized records.

### Mart Layer

Contains analytics-ready datasets, including:
- Trip lifecycle
- Zone demand
- Vehicle utilisation
- Payment reconciliation outputs
- Mobility analytics

### Audit Layer

Maintains processing information, rejected records, and execution history.

## 7. Mission C – BigQuery Warehouse Design

Mission C focuses on designing the analytical warehouse structure.

Key activities:
- Warehouse database initialization.
- Raw, refined, mart, and audit schemas.
- Synthetic mobility data generation.
- Raw data loading.
- Refined data processing.
- Data deduplication and validation.
- BigQuery partitioning and clustering design.
- Incremental MERGE SQL templates.

The local implementation uses DuckDB for warehouse development and verification.

## 8. Mission D – Event and Trip Lifecycle Processing

Mission D reconstructs trip lifecycles from mobility event records.

Implemented capabilities:
- Event ordering and grouping.
- Trip lifecycle reconstruction.
- Completed and cancelled trip identification.
- Cancellation-stage analysis.
- Trip duration calculation.
- Pickup waiting-time calculation.
- Rejected-event auditing.
- Lifecycle analytics.
- Automated validation tests.

### Mission D processing results

| Metric | Result |
|---|---:|
| Source events | 118,943 |
| Unique trips | 25,000 |
| Valid trips | 25,000 |
| Invalid trips | 0 |
| Completed trips | 21,952 |
| Cancelled trips | 3,048 |
| Rejected events | 0 |
| Automated tests passed | 9/9 |

Average trip duration: **34.83 minutes**

Average pickup wait: **14.53 minutes**

## 9. Repository Structure

```text
CityPulse-GCP-Mobility-Intelligence/
│
├── contracts/
│
├── data/
│   ├── raw/
│   ├── quarantine/
│   ├── refined/
│   └── mart/
│
├── docs/
│
├── screenshots/
│
├── sql/
│   ├── raw/
│   ├── refined/
│   └── marts/
│
├── src/
│   ├── ingestion/
│   ├── processing/
│   ├── warehouse/
│   ├── lifecycle/
│   ├── reconciliation/
│   └── analytics/
│
├── tests/
│   ├── failure_injection/
│   └── validation/
│
├── README.md
├── requirements.txt
└── .gitignore
```

## 10. Local Setup

### Prerequisites

- Python 3.13 or a compatible Python 3 version.
- Git.
- Visual Studio Code.
- Google Cloud account for actual cloud deployment.
- Access to the required GCP project and services for cloud execution.

### Clone the repository

```bash
git clone https://github.com/ayujais45/CityPulse-GCP-Mobility-Intelligence.git
cd CityPulse-GCP-Mobility-Intelligence
```

### Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

## 11. Mission D Execution

Run the local lifecycle processing scripts from the project root.

```bash
python src/warehouse/warehouse_setup.py
python src/warehouse/generate_and_load.py
python src/warehouse/refined_processing.py
python src/lifecycle/trip_lifecycle_processor.py
python src/lifecycle/lifecycle_analytics.py
python src/lifecycle/lifecycle_validation_tests.py
python src/lifecycle/final_warehouse_verification.py
```

The warehouse setup and data-generation steps initialize the local database. If the database and source data already exist, do not rerun initialization or generation unnecessarily.

## 12. Testing and Validation

The platform includes validation activities across data ingestion, processing, lifecycle reconstruction, analytics, and recovery.

Mission D automated tests cover:
- Source and lifecycle record consistency.
- Duplicate trip identifiers.
- Missing trip identifiers.
- Valid lifecycle statuses.
- Completed-trip performance metrics.
- Cancellation-stage validation.
- Lifecycle validity flags.
- Analytics table availability.
- Completed and cancelled trip reconciliation.

Latest Mission D result: **9 passed, 0 failed**.

## 13. Cloud Deployment Considerations

For deployment to Google Cloud:

1. Configure the GCP project and required IAM permissions.
2. Create the required Cloud Storage buckets.
3. Configure Pub/Sub topics and subscriptions.
4. Create BigQuery datasets and tables.
5. Apply the SQL transformation and MERGE templates.
6. Configure monitoring, auditing, and recovery.
7. Execute cloud validation and integration tests.

BigQuery SQL templates require the placeholder `YOUR_GCP_PROJECT_ID` to be replaced with the actual project ID. Dataset and table schemas must be verified before execution.

## 14. Expected Project Outcomes

- Structured mobility data ingestion.
- Reliable streaming event processing.
- Validated and deduplicated data.
- Reconstructed trip lifecycles.
- Payment reconciliation.
- Mobility and operational analytics.
- Governed cloud data access.
- Failure recovery and audit capabilities.

## 15. Current Implementation Status

Mission C and Mission D have completed their local DuckDB implementation and verification activities.

The remaining missions are handled by their assigned team members. Final project integration, cross-mission testing, and actual GCP deployment must be verified separately.

## 16. Conclusion

CityPulse demonstrates an end-to-end mobility data engineering approach combining ingestion, event processing, warehouse design, lifecycle reconstruction, analytics, governance, and recovery.

The platform is designed to transform raw mobility events into reliable, validated, and analytics-ready information that can support transportation and operational decision-making.

---

**Project:** CityPulse – GCP Mobility Intelligence Platform  
**Hackathon:** Day 09 – GCP Data Engineering  
**Repository:** https://github.com/ayujais45/CityPulse-GCP-Mobility-Intelligence