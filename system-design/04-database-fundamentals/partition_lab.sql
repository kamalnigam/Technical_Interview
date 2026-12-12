-- PostgreSQL. Use a fresh session. All tables are temporary.
CREATE TEMP TABLE return_events (
    occurred_on date NOT NULL,
    event_id bigint NOT NULL,
    order_id bigint NOT NULL,
    PRIMARY KEY (occurred_on, event_id)
) PARTITION BY RANGE (occurred_on);
CREATE TEMP TABLE events_jan PARTITION OF return_events
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TEMP TABLE events_feb PARTITION OF return_events
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
CREATE TEMP TABLE events_mar PARTITION OF return_events
    FOR VALUES FROM ('2026-03-01') TO ('2026-04-01');

INSERT INTO return_events
SELECT DATE '2026-01-01' + n / 1000, n, n % 1000
FROM generate_series(0,89999) AS g(n);
ANALYZE return_events;

-- A. Pruning without an order_id index.
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
SELECT * FROM return_events WHERE order_id = 42
AND occurred_on >= DATE '2026-02-01' AND occurred_on < DATE '2026-03-01';

-- B. Same result, local index access.
CREATE INDEX event_lookup ON return_events (order_id, occurred_on);
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
SELECT * FROM return_events WHERE order_id = 42
AND occurred_on >= DATE '2026-02-01' AND occurred_on < DATE '2026-03-01';

-- C. A different question. Indexes remain usable but no month can be excluded.
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
SELECT * FROM return_events WHERE order_id = 42;

DO $$
BEGIN
    IF (SELECT count(*) FROM return_events WHERE order_id = 42) <> 90
       OR (SELECT count(*) FROM events_feb WHERE order_id = 42) <> 28
       OR (SELECT tableoid FROM return_events WHERE event_id = 31000)
           IS DISTINCT FROM 'events_feb'::regclass
    THEN RAISE EXCEPTION 'Unexpected event routing';
    END IF;
    BEGIN
        INSERT INTO return_events VALUES ('2026-04-01', 90000, 0);
        RAISE EXCEPTION 'Unexpected April partition';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE 'April is outside the provisioned range';
    END;
END;
$$;
-- D. Detach preserves January separately. A repeated event_id on another
-- date passes the composite key. Roll back both experiments.
BEGIN;
ALTER TABLE return_events DETACH PARTITION events_jan;
INSERT INTO return_events VALUES ('2026-03-01', 31000, 0);
DO $$
BEGIN
    IF (SELECT count(*) FROM events_jan) <> 31000
       OR (SELECT count(*) FROM return_events) <> 59001
       OR (SELECT count(*) FROM return_events WHERE event_id = 31000) <> 2
    THEN RAISE EXCEPTION 'Unexpected detach or key behavior';
    END IF;
END;
$$;
ROLLBACK;
SELECT count(*) AS restored_rows FROM return_events;
