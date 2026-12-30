
-- ============================================================
-- CITYPULSE: BIGQUERY WAREHOUSE DESIGN
-- Mission C | BigQuery Standard SQL
-- Replace YOUR_GCP_PROJECT_ID with your actual GCP project ID.
-- ============================================================

-- 1. CREATE WAREHOUSE DATASETS

CREATE SCHEMA IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw`;

CREATE SCHEMA IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_refined`;

CREATE SCHEMA IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_mart`;

CREATE SCHEMA IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_audit`;


-- ============================================================
-- 2. RAW LAYER
-- Preserve source data and ingestion metadata.
-- ============================================================

CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.trips`
(
    trip_id STRING,
    booking_id STRING,
    rider_id STRING,
    driver_id STRING,
    vehicle_id STRING,
    pickup_zone STRING,
    drop_zone STRING,
    booking_time TIMESTAMP,
    trip_start_time TIMESTAMP,
    trip_end_time TIMESTAMP,
    trip_status STRING,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(booking_time)
CLUSTER BY pickup_zone, trip_status, driver_id
OPTIONS(require_partition_filter = TRUE);


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.gps_events`
(
    event_id STRING,
    trip_id STRING,
    vehicle_id STRING,
    event_time TIMESTAMP,
    latitude FLOAT64,
    longitude FLOAT64,
    speed_kmph FLOAT64,
    heading FLOAT64,
    device_id STRING,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(event_time)
CLUSTER BY vehicle_id, trip_id;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.payments`
(
    payment_id STRING,
    trip_id STRING,
    payment_time TIMESTAMP,
    amount NUMERIC,
    payment_status STRING,
    payment_method STRING,
    transaction_reference STRING,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(payment_time)
CLUSTER BY payment_status, trip_id;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.stream_events`
(
    event_id STRING,
    event_type STRING,
    event_time TIMESTAMP,
    publish_time TIMESTAMP,
    schema_version STRING,
    payload JSON,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(event_time)
CLUSTER BY event_type, event_id;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.vehicles`
(
    vehicle_id STRING,
    vehicle_type STRING,
    capacity INT64,
    service_zone STRING,
    active_flag BOOL,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
CLUSTER BY service_zone, vehicle_type;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.drivers`
(
    driver_id STRING,
    driver_type STRING,
    home_zone STRING,
    active_flag BOOL,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
CLUSTER BY home_zone, driver_type;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_raw.service_incidents`
(
    incident_id STRING,
    trip_id STRING,
    incident_time TIMESTAMP,
    incident_type STRING,
    severity STRING,
    resolution_status STRING,
    ingestion_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(incident_time)
CLUSTER BY severity, incident_type, trip_id;


-- ============================================================
-- 3. REFINED LAYER
-- Cleaned, deduplicated and standardized records.
-- ============================================================

CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_refined.trips`
(
    trip_id STRING,
    booking_id STRING,
    rider_id STRING,
    driver_id STRING,
    vehicle_id STRING,
    pickup_zone STRING,
    drop_zone STRING,
    booking_time TIMESTAMP,
    trip_start_time TIMESTAMP,
    trip_end_time TIMESTAMP,
    trip_status STRING,
    trip_duration_minutes FLOAT64,
    pickup_wait_minutes FLOAT64,
    processing_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(booking_time)
CLUSTER BY pickup_zone, trip_status, vehicle_id;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_refined.trip_events`
(
    event_id STRING,
    trip_id STRING,
    event_type STRING,
    event_time TIMESTAMP,
    source_sequence INT64,
    processing_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(event_time)
CLUSTER BY trip_id, event_type;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_refined.gps_events`
(
    event_id STRING,
    trip_id STRING,
    vehicle_id STRING,
    event_time TIMESTAMP,
    latitude FLOAT64,
    longitude FLOAT64,
    speed_kmph FLOAT64,
    heading FLOAT64,
    device_id STRING,
    processing_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(event_time)
CLUSTER BY vehicle_id, trip_id;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_refined.payments`
(
    payment_id STRING,
    trip_id STRING,
    payment_time TIMESTAMP,
    amount NUMERIC,
    payment_status STRING,
    payment_method STRING,
    transaction_reference STRING,
    processing_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(payment_time)
CLUSTER BY trip_id, payment_status;


-- ============================================================
-- 4. MART LAYER
-- Analytics-ready tables.
-- ============================================================

CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_mart.trip_lifecycle`
(
    trip_id STRING,
    current_status STRING,
    first_event_time TIMESTAMP,
    last_event_time TIMESTAMP,
    trip_duration_minutes FLOAT64,
    pickup_wait_minutes FLOAT64,
    cancellation_stage STRING,
    lifecycle_valid BOOL,
    updated_at TIMESTAMP
)
PARTITION BY DATE(first_event_time)
CLUSTER BY current_status, cancellation_stage;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_mart.zone_demand`
(
    service_zone STRING,
    window_start TIMESTAMP,
    window_end TIMESTAMP,
    booking_count INT64,
    completed_trips INT64,
    cancelled_trips INT64,
    updated_at TIMESTAMP
)
PARTITION BY DATE(window_start)
CLUSTER BY service_zone;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_mart.vehicle_utilisation`
(
    vehicle_id STRING,
    vehicle_type STRING,
    service_zone STRING,
    completed_trips INT64,
    total_trip_minutes FLOAT64,
    updated_at TIMESTAMP
)
CLUSTER BY service_zone, vehicle_type;


-- ============================================================
-- 5. AUDIT LAYER
-- Rejected records and pipeline execution history.
-- ============================================================

CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_audit.rejected_events`
(
    rejection_id STRING,
    source_name STRING,
    event_id STRING,
    rejection_reason STRING,
    rejected_record JSON,
    rejection_timestamp TIMESTAMP,
    batch_id STRING
)
PARTITION BY DATE(rejection_timestamp)
CLUSTER BY source_name, rejection_reason;


CREATE TABLE IF NOT EXISTS
`YOUR_GCP_PROJECT_ID.citypulse_audit.processing_runs`
(
    run_id STRING,
    pipeline_name STRING,
    batch_id STRING,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    records_processed INT64,
    records_rejected INT64,
    run_status STRING,
    error_message STRING
)
PARTITION BY DATE(start_time)
CLUSTER BY pipeline_name, run_status;


-- ============================================================
-- END OF CITYPULSE BIGQUERY WAREHOUSE DESIGN
-- ============================================================
