# CityPulse – GCP Mobility Intelligence Platform
### Real-Time Mobility Intelligence and BigQuery Analytics

## 1. Project Overview

CityPulse is a mobility data engineering and analytics project designed to process transportation-related data and transform it into meaningful operational insights.

The platform focuses on collecting, organizing, processing, validating, and analysing mobility information from multiple sources, including trip records, GPS events, drivers, vehicles, payments, and service incidents.

The project follows a data engineering architecture that uses Google Cloud technologies as its proposed cloud platform, together with Python, SQL, and a local DuckDB environment for development and validation.

The overall objective is to demonstrate how mobility data can be transformed into reliable datasets that support trip monitoring, lifecycle analysis, operational reporting, and data-driven decision-making.

The project is developed as part of the **Day 09 – GCP Data Engineering Hackathon**.

## 2. Project Objectives

- Design a scalable mobility data engineering architecture.
- Organize incoming mobility data from multiple sources.
- Support event-based data ingestion and streaming workflows.
- Develop structured raw, refined, and analytical data layers.
- Process and reconstruct trip lifecycle information.
- Handle data quality issues and validate records.
- Prepare warehouse queries and incremental processing logic.
- Generate meaningful mobility analytics.
- Perform failure-injection and recovery testing.
- Maintain documentation and reproducible project code.

## 3. Technologies and Tools

| Technology | Purpose |
|---|---|
| Python | Data processing, lifecycle reconstruction, validation |
| SQL | Warehouse queries, transformations, and analytics |
| DuckDB | Local analytical warehouse and validation |
| Google Cloud Storage | Proposed cloud data storage |
| Google Cloud Pub/Sub | Proposed event ingestion and streaming |
| Google BigQuery | Target cloud data warehouse and analytics |
| Pandas | Data manipulation |
| PyArrow | Columnar data processing support |
| Pytest | Automated testing |
| Git and GitHub | Version control and collaboration |
| Visual Studio Code | Development environment |

## 4. Proposed System Architecture

The CityPulse architecture is organized into the following stages:

1. **Data Sources:** Mobility datasets such as trips, GPS events, drivers, vehicles, payments, and service incidents.
2. **Data Ingestion:** Cloud Storage and Pub/Sub are the planned components for receiving and organizing batch and event data.
3. **Raw Data Layer:** Stores incoming source data.
4. **Refined Data Layer:** Cleans, standardizes, validates, and transforms records.
5. **Analytics and Warehouse Layer:** Organizes processed data for analytical queries and reporting.
6. **Business Analytics:** Generates trip lifecycle, cancellation, duration, and mobility insights.
7. **Validation and Recovery:** Checks data consistency and supports reliability testing.

**Note:** The repository includes a local DuckDB implementation and BigQuery SQL preparation. Actual deployment and execution of the complete Google Cloud architecture must be verified separately.

## 5. Team Members and Mission Allocation

| Team Member | Assigned Responsibility |
|---|---|
| Jangam Pallavi | Missions A and B |
| Ayushi Jaiswal | Missions C and D |
| Chalamsetty Nivas Krishna | Missions E and F |
| Duttala Navadeep Reddy | Mission G |
| Yerraguntla Koushik | Mandatory Failure-Injection and Recovery Drill and Advanced Extensions |

## 6. Mission-wise Project Description

### Mission A – Data Ingestion and Data Contracts

Focuses on the initial data ingestion component and organizing incoming mobility data according to defined data requirements and contracts.

### Mission B – Event Streaming

Focuses on the event-streaming component, including the handling of mobility events and event-time processing.

### Mission C – Data Warehouse Design and Processing

Focuses on:

- Designing raw, refined, and analytical data layers.
- Setting up the local analytical warehouse.
- Loading mobility datasets.
- Processing and standardizing source records.
- Preparing BigQuery warehouse SQL.
- Designing incremental MERGE operations.
- Maintaining processing and audit information.

### Mission D – Trip Lifecycle Processing and Analytics

Focuses on:

- Reconstructing trip lifecycle information.
- Processing trip events.
- Identifying completed and cancelled trips.
- Validating lifecycle consistency.
- Generating trip analytics.
- Performing automated validation tests.
- Verifying final warehouse results.

### Mission E – Assigned Data Engineering Component

Covers the data engineering responsibilities allocated to the team member, contributing to the overall mobility intelligence pipeline.

### Mission F – Assigned Data Engineering Component

Covers the additional assigned processing and integration responsibilities within the overall project.

### Mission G – Assigned Platform Component

Contributes the assigned platform functionality and integration required by the overall project.

### Mandatory Failure-Injection and Recovery Drill

Focuses on testing system reliability by introducing controlled failures, observing system behaviour, and evaluating recovery procedures. Advanced extensions are also part of this responsibility.

## 7. Dataset Description

The project includes the following source datasets:

| Dataset | Description |
|---|---|
| trips.csv | Mobility trip records |
| gps_events.json | GPS location events |
| payments.csv | Trip payment information |
| drivers.csv | Driver information |
| vehicles.csv | Vehicle information |
| service_incidents.csv | Service incident records |
| stream_events.json | Trip-related event records |

The datasets are maintained under the `data/raw/` directory.

## 8. Repository Structure

```text
CityPulse-GCP-Mobility-Intelligence/
│
├── data/
│   ├── raw/
│   │   ├── drivers.csv
│   │   ├── gps_events.json
│   │   ├── payments.csv
│   │   ├── service_incidents.csv
│   │   ├── stream_events.json
│   │   ├── trips.csv
│   │   └── vehicles.csv
│   │
│   └── CityPulse_Warehouse.duckdb
│
├── docs/
│   ├── Mission_C_Warehouse_Design.md
│   ├── Mission_D_Lifecycle_Processing.md
│   ├── CityPulse_Architecture.md
│   └── CityPulse_Testing_Report.md
│
├── screenshots/
│   └── Mission C and Mission D implementation screenshots
│
├── sql/
│   ├── raw/
│   │   └── bigquery_warehouse_design.sql
│   ├── refined/
│   │   └── incremental_merge.sql
│   └── marts/
│       └── trip_lifecycle_analytics.sql
│
├── src/
│   ├── warehouse/
│   │   ├── warehouse_setup.py
│   │   ├── generate_and_load.py
│   │   └── refined_processing.py
│   │
│   └── lifecycle/
│       ├── trip_lifecycle_processor.py
│       ├── lifecycle_analytics.py
│       ├── lifecycle_validation_tests.py
│       └── final_warehouse_verification.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

*The repository structure may expand as the remaining team missions are integrated.*

## 9. Local Environment Setup

### Prerequisites

- Python 3.10 or later
- Visual Studio Code
- Git
- Required Python packages

### Step 1 – Clone the Repository

```bash
git clone https://github.com/ayujais45/CityPulse-GCP-Mobility-Intelligence.git
```

### Step 2 – Open the Project Directory

```bash
cd CityPulse-GCP-Mobility-Intelligence
```

### Step 3 – Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4 – Run the Implemented Warehouse Components

```bash
python src/warehouse/warehouse_setup.py
python src/warehouse/generate_and_load.py
python src/warehouse/refined_processing.py
```

### Step 5 – Run Trip Lifecycle Processing

```bash
python src/lifecycle/trip_lifecycle_processor.py
```

### Step 6 – Run Lifecycle Analytics

```bash
python src/lifecycle/lifecycle_analytics.py
```

### Step 7 – Run Automated Validation

```bash
python -m pytest src/lifecycle/lifecycle_validation_tests.py -v
```

### Step 8 – Verify the Final Warehouse

```bash
python src/lifecycle/final_warehouse_verification.py
```

## 10. Verified Implementation Results

The following results were obtained from the local Missions C and D implementation.

### Mission C – Warehouse Processing

| Metric | Result |
|---|---:|
| Total raw records loaded | 221,443 |
| Trip records | 25,000 |
| Vehicle records | 500 |
| Driver records | 1,000 |
| Payment records | 25,000 |
| Service incident records | 1,000 |
| GPS events | 50,000 |
| Stream events | 118,943 |
| Rejected trip records | 0 |

### Mission D – Lifecycle Processing

| Metric | Result |
|---|---:|
| Source trips | 25,000 |
| Lifecycle records | 25,000 |
| Completed trips | 21,952 |
| Cancelled trips | 3,048 |
| Invalid lifecycle records | 0 |
| Rejected events | 0 |
| Average trip duration | 34.83 minutes |
| Average pickup wait | 14.53 minutes |

### Automated Testing

- 9 automated lifecycle validation tests executed.
- 9 tests passed.
- 0 tests failed.
- Final warehouse verification passed.
- Lifecycle records reconciled with source trip records.

These figures represent the verified local implementation, not a completed end-to-end GCP deployment.

## 11. Data Quality and Validation

The implemented validation process checks:

- Source and lifecycle record counts.
- Duplicate trip identifiers.
- Missing trip identifiers.
- Supported final trip statuses.
- Completed-trip consistency.
- Cancelled-trip consistency.
- Lifecycle validity flags.
- Analytics table population.
- Reconciliation of completed and cancelled trips.

The automated test suite confirms that the implemented lifecycle data passes all nine validation checks.

## 12. Documentation and Deliverables

The repository includes:

- Overall project README.
- Mission C warehouse design documentation.
- Mission D lifecycle processing documentation.
- Architecture documentation.
- Testing report.
- Python implementation files.
- SQL scripts.
- Raw mobility datasets.
- Implementation screenshots.
- Python dependency requirements.

## 13. Current Project Status

The repository contains the local warehouse and lifecycle implementation for Missions C and D, along with prepared BigQuery SQL and project documentation.

The remaining team missions and the failure-injection activity are part of the overall project allocation. Their implementation and integration should be confirmed through the corresponding team deliverables.

The complete cloud architecture is a target design; live GCP deployment and end-to-end cloud execution are not claimed as verified by this repository.

## 14. Future Enhancements

- Complete integration of all team missions.
- Deploy the ingestion and streaming components on Google Cloud.
- Execute warehouse transformations in BigQuery.
- Integrate automated cloud data quality monitoring.
- Improve failure recovery and retry mechanisms.
- Develop mobility dashboards and real-time operational reports.
- Expand analytics for demand forecasting and vehicle utilization.

## 15. Conclusion

CityPulse demonstrates a structured approach to mobility data engineering by combining data ingestion concepts, warehouse design, data processing, trip lifecycle reconstruction, analytics, and validation.

The project establishes a foundation for transforming mobility data into reliable analytical information and provides a path toward a fully integrated Google Cloud-based mobility intelligence platform.

---

# Mission A - Cloud Storage Landing

## Storage Organization

Storage is organized by layer, source, ingestion date, and batch ID.

Structure:

```text
storage/{layer}/{source}/ingestion_date={date}/batch_id={batch_id}/
```

## Layers

- Raw: Preserves original incoming events.
- Quarantine: Stores invalid events with reason codes.
- Curated: Stores validated events for downstream processing.

## Data Integrity and Metadata

- Object identity is recorded in the ingestion manifest.
- SHA-256 checksums are generated for incoming objects.
- Ingestion timestamps and processing states are recorded.
- Manifest records include batch ID, ingestion date, and reason codes.

## Data Contracts

- GPS contract schema version: 1.0
- Trip contract schema version: 1.0
- GPS coordinates, speed, and heading use accepted ranges.
- Trip events use supported trip status values.
- Invalid events are quarantined.

## Retention Policy

- Raw data retention: 90 days.
- Quarantine data retention: 30 days.
- Curated data retention: 365 days.

## Versioning

Object versioning is planned to protect against accidental overwrite or deletion.

## Lifecycle Decisions

- Raw objects: Transition to Nearline storage after 30 days.
- Quarantine objects: Delete after 30 days.
- Curated objects: Delete after 365 days.

## Deployment Note

This mission was implemented as a local storage simulation. Cloud storage lifecycle and versioning settings are documented design decisions and were not deployed to an actual GCP bucket.