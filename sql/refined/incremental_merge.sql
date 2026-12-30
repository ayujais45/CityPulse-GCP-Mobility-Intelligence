
-- ============================================================
-- CITYPULSE - INCREMENTAL MERGE PROCESSING
-- Mission C | BigQuery Standard SQL
-- ============================================================

-- Add source ingestion metadata to the refined target.
-- This allows us to compare source versions safely.

ALTER TABLE
`YOUR_GCP_PROJECT_ID.citypulse_refined.trips`
ADD COLUMN IF NOT EXISTS source_ingestion_timestamp TIMESTAMP;


ALTER TABLE
`YOUR_GCP_PROJECT_ID.citypulse_refined.trip_events`
ADD COLUMN IF NOT EXISTS source_ingestion_timestamp TIMESTAMP;


-- ============================================================
-- 1. INCREMENTAL TRIP MERGE
-- One current record per trip_id.
-- Latest source ingestion wins.
-- ============================================================

MERGE
`YOUR_GCP_PROJECT_ID.citypulse_refined.trips` AS T

USING (
    SELECT
        trip_id,
        booking_id,
        rider_id,
        driver_id,
        vehicle_id,
        pickup_zone,
        drop_zone,
        booking_time,
        trip_start_time,
        trip_end_time,
        trip_status,

        CASE
            WHEN trip_start_time IS NOT NULL
             AND trip_end_time IS NOT NULL
             AND trip_end_time >= trip_start_time
            THEN TIMESTAMP_DIFF(
                trip_end_time,
                trip_start_time,
                SECOND
            ) / 60.0
            ELSE NULL
        END AS trip_duration_minutes,

        CASE
            WHEN trip_start_time IS NOT NULL
             AND booking_time IS NOT NULL
             AND trip_start_time >= booking_time
            THEN TIMESTAMP_DIFF(
                trip_start_time,
                booking_time,
                SECOND
            ) / 60.0
            ELSE NULL
        END AS pickup_wait_minutes,

        ingestion_timestamp AS source_ingestion_timestamp,
        batch_id

    FROM
    `YOUR_GCP_PROJECT_ID.citypulse_raw.trips`

    WHERE trip_id IS NOT NULL
      AND booking_time IS NOT NULL
      AND pickup_zone IS NOT NULL
      AND drop_zone IS NOT NULL
      AND NOT (
          trip_start_time IS NOT NULL
          AND trip_end_time IS NOT NULL
          AND trip_end_time < trip_start_time
      )

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY trip_id
        ORDER BY ingestion_timestamp DESC
    ) = 1

) AS S

ON T.trip_id = S.trip_id

WHEN MATCHED
 AND S.source_ingestion_timestamp >
     COALESCE(
         T.source_ingestion_timestamp,
         TIMESTAMP '1970-01-01 00:00:00 UTC'
     )

THEN UPDATE SET
    booking_id = S.booking_id,
    rider_id = S.rider_id,
    driver_id = S.driver_id,
    vehicle_id = S.vehicle_id,
    pickup_zone = S.pickup_zone,
    drop_zone = S.drop_zone,
    booking_time = S.booking_time,
    trip_start_time = S.trip_start_time,
    trip_end_time = S.trip_end_time,
    trip_status = S.trip_status,
    trip_duration_minutes = S.trip_duration_minutes,
    pickup_wait_minutes = S.pickup_wait_minutes,
    source_ingestion_timestamp =
        S.source_ingestion_timestamp,
    processing_timestamp = CURRENT_TIMESTAMP(),
    batch_id = S.batch_id

WHEN NOT MATCHED THEN
INSERT (
    trip_id,
    booking_id,
    rider_id,
    driver_id,
    vehicle_id,
    pickup_zone,
    drop_zone,
    booking_time,
    trip_start_time,
    trip_end_time,
    trip_status,
    trip_duration_minutes,
    pickup_wait_minutes,
    processing_timestamp,
    batch_id,
    source_ingestion_timestamp
)
VALUES (
    S.trip_id,
    S.booking_id,
    S.rider_id,
    S.driver_id,
    S.vehicle_id,
    S.pickup_zone,
    S.drop_zone,
    S.booking_time,
    S.trip_start_time,
    S.trip_end_time,
    S.trip_status,
    S.trip_duration_minutes,
    S.pickup_wait_minutes,
    CURRENT_TIMESTAMP(),
    S.batch_id,
    S.source_ingestion_timestamp
);


-- ============================================================
-- 2. INCREMENTAL TRIP EVENT MERGE
-- One current record per event_id.
-- ============================================================

MERGE
`YOUR_GCP_PROJECT_ID.citypulse_refined.trip_events` AS T

USING (
    SELECT
        event_id,
        JSON_VALUE(payload, '$.trip_id') AS trip_id,
        event_type,
        event_time,
        SAFE_CAST(
            JSON_VALUE(payload, '$.source_sequence')
            AS INT64
        ) AS source_sequence,
        ingestion_timestamp AS source_ingestion_timestamp,
        batch_id

    FROM
    `YOUR_GCP_PROJECT_ID.citypulse_raw.stream_events`

    WHERE event_id IS NOT NULL
      AND JSON_VALUE(payload, '$.trip_id') IS NOT NULL
      AND event_type IS NOT NULL
      AND event_time IS NOT NULL

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY event_id
        ORDER BY ingestion_timestamp DESC
    ) = 1

) AS S

ON T.event_id = S.event_id

WHEN MATCHED
 AND S.source_ingestion_timestamp >
     COALESCE(
         T.source_ingestion_timestamp,
         TIMESTAMP '1970-01-01 00:00:00 UTC'
     )

THEN UPDATE SET
    trip_id = S.trip_id,
    event_type = S.event_type,
    event_time = S.event_time,
    source_sequence = S.source_sequence,
    source_ingestion_timestamp =
        S.source_ingestion_timestamp,
    processing_timestamp = CURRENT_TIMESTAMP(),
    batch_id = S.batch_id

WHEN NOT MATCHED THEN
INSERT (
    event_id,
    trip_id,
    event_type,
    event_time,
    source_sequence,
    processing_timestamp,
    batch_id,
    source_ingestion_timestamp
)
VALUES (
    S.event_id,
    S.trip_id,
    S.event_type,
    S.event_time,
    S.source_sequence,
    CURRENT_TIMESTAMP(),
    S.batch_id,
    S.source_ingestion_timestamp
);


-- ============================================================
-- 3. VERIFICATION
-- ============================================================

SELECT
    'refined.trips' AS table_name,
    COUNT(*) AS total_records,
    COUNT(DISTINCT trip_id) AS unique_keys
FROM
`YOUR_GCP_PROJECT_ID.citypulse_refined.trips`

UNION ALL

SELECT
    'refined.trip_events',
    COUNT(*),
    COUNT(DISTINCT event_id)
FROM
`YOUR_GCP_PROJECT_ID.citypulse_refined.trip_events`;


-- ============================================================
-- END OF INCREMENTAL MERGE
-- ============================================================
