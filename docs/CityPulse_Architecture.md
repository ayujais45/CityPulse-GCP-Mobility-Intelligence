# CityPulse – GCP Mobility Intelligence Platform
## Overall Project Architecture

### 1. Project Overview

CityPulse is a mobility intelligence and analytics platform designed to process transportation data, reconstruct trip lifecycles, monitor mobility events, and generate analytical insights.

The project uses a layered data engineering architecture. It is designed around Google Cloud services, with a local DuckDB implementation used for the completed warehouse and lifecycle processing work.

### 2. Architecture Objectives

- Ingest mobility data from multiple sources.
- Process structured and semi-structured transportation events.
- Maintain raw, refined, and analytical data layers.
- Reconstruct trip lifecycles from chronological events.
- Validate data quality and identify inconsistent records.
- Support incremental processing and warehouse analytics.
- Provide a foundation for future GCP deployment.

### 3. High-Level Architecture

```text
        MOBILITY DATA SOURCES
                  |
                  v
       DATA INGESTION LAYER
       CSV / JSON / Event Data
                  |
                  v
            RAW LAYER
       Original Source Records
                  |
                  v
          REFINED LAYER
    Cleaning and Standardization
                  |
                  v
       LIFECYCLE PROCESSING
   Event Ordering and Reconstruction
                  |
                  v
           MART LAYER
   Lifecycle and Mobility Analytics
                  |
                  v
       REPORTING AND INSIGHTS
                  |
                  v
       DATA QUALITY AND AUDIT
```

### 4. Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Data processing | Pandas |
| Local analytical warehouse | DuckDB |
| Cloud object storage target | Google Cloud Storage |
| Streaming target | Google Cloud Pub/Sub |
| Cloud analytical warehouse target | Google BigQuery |
| Data interchange | CSV, JSON, Parquet |
| Query language | SQL |
| Testing | Pytest and Python validation scripts |
| Version control | Git and GitHub |

### 5. Data Architecture

#### Raw Layer

Stores source data in its original form.

Current datasets include:

- Trips
- Vehicles
- Drivers
- Payments
- GPS events
- Service incidents
- Streaming events

#### Refined Layer

Contains standardized and processed data derived from raw source records.

Current refined tables include:

- `refined.trips`
- `refined.trip_events`
- `refined.gps_events`
- `refined.payments`

#### Mart Layer

Contains analytical tables prepared for reporting and mobility insights.

Current tables include:

- `mart.trip_lifecycle`
- `mart.zone_demand`
- `mart.vehicle_utilisation`
- `mart.lifecycle_analytics`

#### Audit Layer

Maintains processing and data-quality information.

Current tables include:

- `audit.rejected_events`
- `audit.processing_runs`

### 6. Trip Lifecycle Processing

The lifecycle processor reconstructs trip progress using chronological event information.

Normal trip progression:

```text
BOOKED
   |
   v
DRIVER_ASSIGNED
   |
   v
ARRIVED
   |
   v
STARTED
   |
   v
COMPLETED
```

Trips can also be cancelled at supported intermediate stages.

The processor groups events by trip identifier and orders them using event time, source sequence, and event identifier.

### 7. Team Mission Allocation

| Mission | Assigned member | Responsibility |
|---|---|---|
| Mission A | Jangam Pallavi | Assigned ingestion work |
| Mission B | Jangam Pallavi | Assigned processing work |
| Mission C | Ayushi Jaiswal | Warehouse design and refined processing |
| Mission D | Ayushi Jaiswal | Trip lifecycle processing and analytics |
| Mission E | Chalamsetty Nivas Krishna | Assigned mission implementation |
| Mission F | Chalamsetty Nivas Krishna | Assigned mission implementation |
| Mission G | Duttala Navadeep Reddy | Assigned mission implementation |
| Failure injection and recovery drill | Koushik | Mandatory recovery testing and advanced extensions |

### 8. Current Implementation Status

**Completed locally:**

- Mission C warehouse setup and data loading.
- Raw and refined data processing.
- BigQuery warehouse design SQL template.
- Incremental MERGE SQL template.
- Mission D lifecycle reconstruction.
- Lifecycle analytics and validation.
- Automated lifecycle validation tests.
- Documentation and execution evidence.

**Cloud deployment status:**

Google Cloud Storage, Pub/Sub, and BigQuery are included in the target architecture and project dependencies. BigQuery SQL files currently serve as deployment templates. The completed warehouse and lifecycle processing described here run locally using DuckDB.

Actual GCP resource provisioning and cloud execution should be completed and verified before claiming cloud deployment.

### 9. Repository Structure

```text
CityPulse-GCP-Mobility-Intelligence/
|
|-- data/
|   |-- raw/
|   |-- CityPulse_Warehouse.duckdb (local generated database)
|
|-- docs/
|   |-- CityPulse_Architecture.md
|   |-- CityPulse_Testing_Report.md
|   |-- Mission_C_Warehouse_Design.md
|   |-- Mission_D_Lifecycle_Processing.md
|
|-- screenshots/
|
|-- sql/
|   |-- raw/
|   |-- refined/
|   |-- marts/
|
|-- src/
|   |-- warehouse/
|   |-- lifecycle/
|
|-- README.md
|-- requirements.txt
|-- .gitignore
```

### 10. Conclusion

CityPulse establishes a layered mobility data engineering solution with local warehouse processing, lifecycle reconstruction, analytical outputs, and validation. The architecture provides a foundation for integrating the remaining team missions and deploying the complete solution to Google Cloud.