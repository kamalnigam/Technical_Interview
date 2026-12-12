-- Run after reservation.sql in the same fresh session at READ COMMITTED.
-- Use autocommit so the committed first attempt survives the simulated retry.
-- Only the temporary tables and function created by reservation.sql are used.
INSERT INTO pg_temp.inventory VALUES ('B', 3);

-- Fail the outbox write, after the reservation function has decremented stock.
ALTER TABLE pg_temp.outbox ADD CONSTRAINT lab_block_b CHECK (sku <> 'B');
DO $$
DECLARE
    failed_constraint text;
BEGIN
    BEGIN
        PERFORM pg_temp.reserve(11, 'order-B', 'B', 2);
        RAISE EXCEPTION 'Expected the injected outbox failure';
    EXCEPTION WHEN check_violation THEN
        GET STACKED DIAGNOSTICS failed_constraint = CONSTRAINT_NAME;
        IF failed_constraint <> 'lab_block_b' THEN RAISE; END IF;
    END;
    IF (SELECT available FROM pg_temp.inventory WHERE sku = 'B') IS DISTINCT FROM 3
       OR EXISTS (SELECT FROM pg_temp.requests WHERE sku = 'B')
       OR EXISTS (SELECT FROM pg_temp.outbox WHERE sku = 'B')
    THEN RAISE EXCEPTION 'Partial reservation escaped the failed block';
    END IF;
END;
$$;
ALTER TABLE pg_temp.outbox DROP CONSTRAINT lab_block_b;

-- Treat the first reply as lost. The retry must return the saved outcome.
BEGIN;
SELECT pg_temp.reserve(11, 'order-B', 'B', 2) AS first_attempt;
COMMIT;
SELECT pg_temp.reserve(11, 'order-B', 'B', 2) AS replay;

-- A different buyer asks for the last unit but aborts before commit.
BEGIN;
SELECT pg_temp.reserve(12, 'cancelled', 'B', 1) AS provisional;
ROLLBACK;

DO $$
BEGIN
    IF (SELECT available FROM pg_temp.inventory WHERE sku = 'B') IS DISTINCT FROM 1
       OR (SELECT count(*) FROM pg_temp.requests WHERE sku = 'B') <> 1
       OR (SELECT count(*) FROM pg_temp.outbox WHERE sku = 'B') <> 1
       OR NOT EXISTS (SELECT FROM pg_temp.requests
          WHERE buyer = 11 AND token = 'order-B' AND outcome = 'confirmed' AND qty = 2)
       OR NOT EXISTS (SELECT FROM pg_temp.outbox
          WHERE buyer = 11 AND token = 'order-B' AND sku = 'B' AND qty = 2)
    THEN RAISE EXCEPTION 'Retry or rollback changed the committed decision';
    END IF;
END;
$$;

SELECT sku, available, 3 - available AS reserved
FROM pg_temp.inventory WHERE sku = 'B';
