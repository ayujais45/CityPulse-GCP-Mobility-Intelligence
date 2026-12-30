
-- ============================================================
-- CITYPULSE: BIGQUERY TRIP LIFECYCLE PROCESSING
-- Mission D - Event and Trip Lifecycle Processing
-- ============================================================
-- Replace YOUR_GCP_PROJECT_ID with your actual GCP project ID.
-- This is a BigQuery deployment template.
-- It is not executed by the local DuckDB implementation.

-- ------------------------------------------------------------
-- 1. Reconstruct trip lifecycle from refined events
-- ------------------------------------------------------------

CREATE OR REPLACE TABLE
  `YOUR_GCP_PROJECT_ID.citypulse_mart.trip_lifecycle`
PARTITION BY DATE(first_event_time)
CLUSTER BY current_status, trip_id
AS

WITH event_summary AS (
    SELECT
        trip_id,

        ARRAY_AGG(
            STRUCT(event_type, event_time, source_sequence, event_id)
            ORDER BY event_time, source_sequence, event_id
        ) AS ordered_events,

        MIN(event_time) AS first_event_time,
        MAX(event_time) AS last_event_time,

        MIN(IF(event_type = 'BOOKED', event_time, NULL))
            AS booked_time,

        MIN(IF(event_type = 'DRIVER_ASSIGNED', event_time, NULL))
            AS driver_assigned_time,

        MIN(IF(event_type = 'ARRIVED', event_time, NULL))
            AS arrived_time,

        MIN(IF(event_type = 'STARTED', event_time, NULL))
            AS started_time,

        MIN(IF(event_type = 'COMPLETED', event_time, NULL))
            AS completed_time,

        MIN(IF(event_type = 'CANCELLED', event_time, NULL))
            AS cancelled_time

    FROM `YOUR_GCP_PROJECT_ID.citypulse_refined.trip_events`
    GROUP BY trip_id
),

lifecycle_states AS (
    SELECT
        *,

        CASE
            WHEN cancelled_time IS NOT NULL THEN 'CANCELLED'
            WHEN completed_time IS NOT NULL THEN 'COMPLETED'
            ELSE 'IN_PROGRESS'
        END AS current_status,

        CASE
            WHEN cancelled_time IS NULL THEN NULL
            WHEN arrived_time IS NOT NULL
                 AND arrived_time < cancelled_time
                THEN 'AFTER_ARRIVED'
            WHEN driver_assigned_time IS NOT NULL
                 AND driver_assigned_time < cancelled_time
                THEN 'AFTER_DRIVER_ASSIGNED'
            WHEN booked_time IS NOT NULL
                 AND booked_time < cancelled_time
                THEN 'AFTER_BOOKED'
            ELSE 'UNKNOWN'
        END AS cancellation_stage

    FROM event_summary
),

validated AS (
    SELECT
        *,

        CASE
            WHEN booked_time IS NULL THEN FALSE

            WHEN current_status = 'COMPLETED'
                THEN driver_assigned_time IS NOT NULL
                 AND arrived_time IS NOT NULL
                 AND started_time IS NOT NULL
                 AND completed_time IS NOT NULL
                 AND booked_time <= driver_assigned_time
                 AND driver_assigned_time <= arrived_time
                 AND arrived_time <= started_time
                 AND started_time <= completed_time
                 AND cancelled_time IS NULL

            WHEN current_status = 'CANCELLED'
                THEN cancelled_time > booked_time
                 AND (
                     driver_assigned_time IS NULL
                     OR booked_time <= driver_assigned_time
                 )
                 AND (
                     arrived_time IS NULL
                     OR (
                         driver_assigned_time IS NOT NULL
                         AND driver_assigned_time <= arrived_time
                     )
                 )
                 AND (
                     started_time IS NULL
                     OR started_time < cancelled_time
                 )
                 AND completed_time IS NULL

            ELSE TRUE
        END AS lifecycle_valid

    FROM lifecycle_states
)

SELECT
    trip_id,
    current_status,
    first_event_time,
    last_event_time,

    CASE
        WHEN current_status = 'COMPLETED'
        THEN TIMESTAMP_DIFF(
            completed_time,
            started_time,
            SECOND
        ) / 60.0
        ELSE NULL
    END AS trip_duration_minutes,

    CASE
        WHEN current_status = 'COMPLETED'
        THEN TIMESTAMP_DIFF(
            started_time,
            booked_time,
            SECOND
        ) / 60.0
        ELSE NULL
    END AS pickup_wait_minutes,

    cancellation_stage,
    lifecycle_valid

FROM validated;


-- ------------------------------------------------------------
-- 2. Create lifecycle status analytics
-- ------------------------------------------------------------

CREATE OR REPLACE TABLE
  `YOUR_GCP_PROJECT_ID.citypulse_mart.lifecycle_status_analytics`
AS

SELECT
    current_status,
    COUNT(*) AS total_trips,
    ROUND(
        COUNT(*) * 100.0 /
        SUM(COUNT(*)) OVER (),
        2
    ) AS percentage
FROM `YOUR_GCP_PROJECT_ID.citypulse_mart.trip_lifecycle`
GROUP BY current_status;


-- ------------------------------------------------------------
-- 3. Create cancellation-stage analytics
-- ------------------------------------------------------------

CREATE OR REPLACE TABLE
  `YOUR_GCP_PROJECT_ID.citypulse_mart.cancellation_stage_analytics`
AS

SELECT
    cancellation_stage,
    COUNT(*) AS cancelled_trips
FROM `YOUR_GCP_PROJECT_ID.citypulse_mart.trip_lifecycle`
WHERE current_status = 'CANCELLED'
GROUP BY cancellation_stage;


-- ------------------------------------------------------------
-- 4. Create trip performance analytics
-- ------------------------------------------------------------

CREATE OR REPLACE TABLE
  `YOUR_GCP_PROJECT_ID.citypulse_mart.trip_performance_analytics`
AS

SELECT
    COUNT(*) AS completed_trips,

    ROUND(AVG(trip_duration_minutes), 2)
        AS average_trip_duration_minutes,

    ROUND(MIN(trip_duration_minutes), 2)
        AS minimum_trip_duration_minutes,

    ROUND(MAX(trip_duration_minutes), 2)
        AS maximum_trip_duration_minutes,

    ROUND(AVG(pickup_wait_minutes), 2)
        AS average_pickup_wait_minutes

FROM `YOUR_GCP_PROJECT_ID.citypulse_mart.trip_lifecycle`
WHERE current_status = 'COMPLETED';


-- ------------------------------------------------------------
-- 5. Lifecycle data quality verification
-- ------------------------------------------------------------

SELECT
    COUNT(*) AS total_lifecycle_records,

    COUNTIF(current_status = 'COMPLETED')
        AS completed_trips,

    COUNTIF(current_status = 'CANCELLED')
        AS cancelled_trips,

    COUNTIF(NOT lifecycle_valid)
        AS invalid_lifecycle_records,

    COUNTIF(trip_id IS NULL)
        AS missing_trip_identifiers,

    COUNTIF(
        current_status = 'COMPLETED'
        AND (
            trip_duration_minutes IS NULL
            OR pickup_wait_minutes IS NULL
        )
    ) AS completed_trip_inconsistencies,

    COUNTIF(
        current_status = 'CANCELLED'
        AND cancellation_stage IS NULL
    ) AS cancelled_trip_inconsistencies

FROM `YOUR_GCP_PROJECT_ID.citypulse_mart.trip_lifecycle`;


-- ============================================================
-- END OF MISSION D BIGQUERY LIFECYCLE ANALYTICS
-- ============================================================
