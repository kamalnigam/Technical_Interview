-- PostgreSQL teaching lab. Use one fresh session at READ COMMITTED.
-- All data and the function are temporary. Run inside the same session.
CREATE TEMP TABLE inventory (
    sku text PRIMARY KEY,
    available integer NOT NULL CHECK (available >= 0)
);
CREATE TEMP TABLE requests (
    buyer bigint NOT NULL,
    token text NOT NULL,
    sku text NOT NULL,
    qty integer NOT NULL CHECK (qty > 0),
    outcome text NOT NULL CHECK (outcome IN ('pending','confirmed','unavailable')),
    PRIMARY KEY (buyer, token)
);
CREATE TEMP TABLE outbox (
    buyer bigint NOT NULL,
    token text NOT NULL,
    sku text NOT NULL,
    qty integer NOT NULL,
    PRIMARY KEY (buyer, token)
);

CREATE FUNCTION pg_temp.reserve(b bigint, k text, s text, q integer)
RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    previous requests%ROWTYPE;
    result text;
BEGIN
    INSERT INTO requests VALUES (b, k, s, q, 'pending')
        ON CONFLICT (buyer, token) DO NOTHING;
    IF NOT FOUND THEN
        SELECT * INTO STRICT previous FROM requests WHERE buyer = b AND token = k;
        IF previous.sku IS DISTINCT FROM s OR previous.qty IS DISTINCT FROM q THEN
            RAISE EXCEPTION 'Request key reused with different input';
        END IF;
        RETURN previous.outcome;
    END IF;

    UPDATE inventory SET available = available - q
        WHERE sku = s AND available >= q;
    IF FOUND THEN
        result := 'confirmed';
        INSERT INTO outbox VALUES (b, k, s, q);
    ELSE
        result := 'unavailable';
    END IF;
    UPDATE requests SET outcome = result WHERE buyer = b AND token = k;
    RETURN result;
END;
$$;

INSERT INTO inventory VALUES ('A', 1);
SELECT pg_temp.reserve(1, 'first', 'A', 1);  -- confirmed
SELECT pg_temp.reserve(1, 'first', 'A', 1);  -- confirmed, replay
SELECT pg_temp.reserve(2, 'other', 'A', 1);  -- unavailable
DO $$
BEGIN
    IF (SELECT available FROM inventory WHERE sku = 'A') <> 0
        OR (SELECT count(*) FROM outbox) <> 1
        OR (SELECT count(*) FROM requests WHERE outcome = 'confirmed') <> 1
        OR (SELECT count(*) FROM requests WHERE outcome = 'unavailable') <> 1
    THEN RAISE EXCEPTION 'Reservation invariant failed';
    END IF;
END;
$$;
