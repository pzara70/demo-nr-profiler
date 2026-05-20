CREATE TABLE IF NOT EXISTS demo_items (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO demo_items (name)
SELECT 'item-' || g
FROM generate_series(1, 100) AS g
ON CONFLICT DO NOTHING;
