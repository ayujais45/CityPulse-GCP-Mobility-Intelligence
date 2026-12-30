
# CityPulse – Mission C: BigQuery Warehouse Design

## 1. Objective

Design a scalable analytical warehouse for CityPulse mobility data.

The warehouse separates data into four logical layers:

- RAW: source data preserved with ingestion metadata.
- REFINED: validated, standardized and deduplicated records.
- MART: analytics-ready business tables.
- AUDIT: pipeline execution history and rejected records.

The local implementation uses DuckDB to simulate warehouse processing.
BigQuery Standard SQL templates are provided separately for cloud deployment.

## 2. Warehouse Architecture

```text
Source Systems
      |
      v
Cloud Storage / Local Raw Files
      |
      v
RAW Layer
      |
      v
Validation and Deduplication
      |
      v
REFINED Layer
      |
      v
Lifecycle and Analytics Processing
      |
      v
MART Layer
      |
      v
BI Dashboards and Reports

AUDIT Layer
   |---- Rejected Records
   |---- Processing Runs
   |---- Pipeline Status
```

## 3. RAW Layer

| Table | Grain | Business Key | Purpose |
|---|---|---|---|
| raw.trips | One row per source trip record | trip_id | Stores original trip information |
| raw.gps_events | One row per GPS event | event_id | Stores vehicle location events |
| raw.payments | One row per payment record | payment_id | Stores payment transactions |
| raw.vehicles | One row per vehicle record | vehicle_id | Stores vehicle details |
| raw.drivers | One row per driver record | driver_id | Stores driver details |
| raw.service_incidents | One row per incident | incident_id | Stores service incidents |
| raw.stream_events | One row per incoming event | event_id | Stores streaming lifecycle events |

All raw tables include ingestion metadata such as ingestion_timestamp and batch_id.

## 4. REFINED Layer

| Table | Grain | Business Key | Transformation |
|---|---|---|---|
| refined.trips | One row per unique trip | trip_id | Validation, deduplication, duration calculation |
| refined.trip_events | One row per unique event | event_id | Event extraction and deduplication |
| refined.gps_events | One row per unique GPS event | event_id | GPS record validation and deduplication |
| refined.payments | One row per unique payment | payment_id | Payment validation and deduplication |

### Data Quality Rules

- Trip ID must not be NULL.
- Booking timestamp must be present.
- Pickup and drop zones must be present.
- Trip end time must not precede trip start time.
- Duplicate event IDs must be removed.
- Duplicate trip IDs must be reduced to one latest source record.

## 5. MART Layer

| Table | Grain | Purpose |
|---|---|---|
| mart.trip_lifecycle | One row per trip | Current trip state and lifecycle metrics |
| mart.zone_demand | One row per zone per five-minute window | Demand and completed/cancelled trip counts |
| mart.vehicle_utilisation | One row per vehicle | Vehicle activity and utilization metrics |

## 6. AUDIT Layer

| Table | Grain | Purpose |
|---|---|---|
| audit.rejected_events | One row per rejected record | Stores rejection reason and source record |
| audit.processing_runs | One row per pipeline run | Stores execution status and processing counts |

## 7. BigQuery Partitioning Strategy

| Table | Partition Column | Reason |
|---|---|---|
| raw.trips | DATE(booking_time) | Efficient date-based trip queries |
| raw.gps_events | DATE(event_time) | Efficient time-based GPS queries |
| raw.payments | DATE(payment_time) | Efficient payment reporting |
| raw.stream_events | DATE(event_time) | Efficient event-time analysis |
| raw.service_incidents | DATE(incident_time) | Efficient incident reporting |
| refined.trips | DATE(booking_time) | Efficient refined trip analysis |
| refined.trip_events | DATE(event_time) | Efficient event processing |
| refined.gps_events | DATE(event_time) | Efficient GPS analysis |
| refined.payments | DATE(payment_time) | Efficient payment analysis |
| mart.trip_lifecycle | DATE(first_event_time) | Efficient lifecycle reporting |
| mart.zone_demand | DATE(window_start) | Efficient demand-window queries |
| audit.rejected_events | DATE(rejection_timestamp) | Efficient audit investigation |
| audit.processing_runs | DATE(start_time) | Efficient pipeline monitoring |

## 8. BigQuery Clustering Strategy

| Table | Cluster Columns |
|---|---|
| raw.trips | pickup_zone, trip_status, driver_id |
| raw.gps_events | vehicle_id, trip_id |
| raw.payments | payment_status, trip_id |
| raw.stream_events | event_type, event_id |
| raw.vehicles | service_zone, vehicle_type |
| raw.drivers | home_zone, driver_type |
| raw.service_incidents | severity, incident_type, trip_id |
| refined.trips | pickup_zone, trip_status, vehicle_id |
| refined.trip_events | trip_id, event_type |
| refined.gps_events | vehicle_id, trip_id |
| refined.payments | trip_id, payment_status |
| mart.trip_lifecycle | current_status, cancellation_stage |
| mart.zone_demand | service_zone |
| audit.rejected_events | source_name, rejection_reason |
| audit.processing_runs | pipeline_name, run_status |

## 9. Processing Results

### Initial RAW Load

| Dataset | Records |
|---|---:|
| Trips | 25,000 |
| GPS Events | 50,000 |
| Payments | 25,000 |
| Vehicles | 500 |
| Drivers | 1,000 |
| Service Incidents | 1,000 |
| Stream Events | 118,943 |
| Total | 221,443 |

### REFINED Processing

| Refined Table | Records |
|---|---:|
| refined.trips | 25,000 |
| refined.trip_events | 118,943 |
| refined.gps_events | 50,000 |
| refined.payments | 25,000 |
| Total | 218,943 |

Rejected trip records: 0

Processing status: SUCCESS

Average trip duration: 34.83 minutes

Average booking-to-start wait: 14.53 minutes

## 10. Incremental Processing

BigQuery MERGE statements are designed to:

- Insert new trip and event records.
- Update records when a newer source version arrives.
- Avoid duplicate business keys.
- Prevent older source versions from overwriting newer versions.
- Support repeatable batch processing.

## 11. Implementation Environment

| Component | Implementation |
|---|---|
| Programming Language | Python |
| Local Warehouse | DuckDB |
| Data Processing | SQL and Python |
| Cloud Warehouse Design | BigQuery Standard SQL |
| Source Data | CSV and JSON |
| Data Volume | 221,443 raw records |

## 12. Deployment Status

The current implementation is a reproducible local warehouse simulation using DuckDB.

BigQuery schemas, partitioning, clustering and MERGE statements are provided as cloud deployment templates. Actual GCP deployment and execution must be completed in a configured GCP project.

## 13. Conclusion

The CityPulse warehouse design provides structured RAW, REFINED, MART and AUDIT layers.

It supports source preservation, data validation, deduplication, incremental processing, operational auditing and scalable analytical reporting.
