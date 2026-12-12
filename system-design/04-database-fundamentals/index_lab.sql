-- PostgreSQL 18+. Use a fresh, disposable session with autocommit enabled.
-- All relations created here are temporary. Run the entire file in one session.
CREATE TEMP TABLE return_lab (
    return_id integer PRIMARY KEY,
    tenant_id integer NOT NULL,
    state text NOT NULL,
    created_at integer NOT NULL,
    amount_cents integer NOT NULL,
    notes text NOT NULL
);
INSERT INTO return_lab
SELECT n, CASE WHEN n <= 50000 THEN 1 ELSE 2 + n % 100 END,
       CASE WHEN n % 10 = 0 THEN 'draft' ELSE 'closed' END,
       n / 100, 100 + n % 5000, repeat('x', 80)
FROM generate_series(1, 100000) AS g(n);
ANALYZE return_lab;
CREATE TEMP VIEW first_page AS
SELECT return_id, created_at, amount_cents
FROM return_lab
WHERE tenant_id = 1 AND state = 'draft'
ORDER BY created_at DESC, return_id DESC LIMIT 20;
CREATE TEMP TABLE expected_page AS SELECT * FROM first_page;

-- A: existing primary key only.
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM first_page;
-- B: narrow B-tree matching equality filters and sort order.
CREATE INDEX return_order ON return_lab
    (tenant_id, state, created_at DESC, return_id DESC);
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM first_page;
SELECT pg_relation_size('pg_temp.return_order') AS narrow_bytes;
DROP INDEX pg_temp.return_order;
-- C: cover the selected amount. Observe Heap Fetches before and after vacuum.
CREATE INDEX return_cover ON return_lab
    (tenant_id, state, created_at DESC, return_id DESC) INCLUDE (amount_cents);
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM first_page;
VACUUM (ANALYZE) pg_temp.return_lab;
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM first_page;
SELECT pg_relation_size('pg_temp.return_cover') AS covering_bytes;
DROP INDEX pg_temp.return_cover;
-- D: specialize for draft requests.
CREATE INDEX return_drafts ON return_lab
    (tenant_id, created_at DESC, return_id DESC) INCLUDE (amount_cents)
    WHERE state = 'draft';
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM first_page;
SELECT pg_relation_size('pg_temp.return_drafts') AS partial_bytes;
-- Check the ordered IDs and the complete rows against the baseline.
DO $$
BEGIN
    IF (SELECT array_agg(return_id ORDER BY created_at DESC, return_id DESC)
        FROM first_page) IS DISTINCT FROM
       (SELECT array_agg(50000 - 10 * i ORDER BY i) FROM generate_series(0,19) AS g(i))
       OR EXISTS ((SELECT * FROM first_page EXCEPT ALL SELECT * FROM expected_page)
                  UNION ALL
                  (SELECT * FROM expected_page EXCEPT ALL SELECT * FROM first_page))
    THEN RAISE EXCEPTION 'Unexpected page contents';
    END IF;
END;
$$;
-- E: clear visibility on a page containing a result. Explain again.
UPDATE pg_temp.return_lab SET notes = 'reviewed' WHERE return_id = 50000;
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM first_page;
