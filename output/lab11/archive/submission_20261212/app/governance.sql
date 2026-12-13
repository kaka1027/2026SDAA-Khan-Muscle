CREATE TABLE IF NOT EXISTS violations (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    type TEXT NOT NULL CHECK (type IN ('ABSENCE', 'OVERDUE', 'DAMAGE')),
    registration_id INTEGER REFERENCES registrations(id),
    reservation_item_id INTEGER REFERENCES reservation_items(id),
    damage_report_id INTEGER REFERENCES damage_reports(id),
    status TEXT NOT NULL DEFAULT 'EFFECTIVE' CHECK (status IN ('EFFECTIVE', 'REVOKED')),
    event_at INTEGER NOT NULL,
    effective_at INTEGER NOT NULL,
    confirmed_by INTEGER REFERENCES users(id),
    severity TEXT CHECK (severity IN ('MINOR', 'SERIOUS')),
    evidence_summary TEXT NOT NULL,
    first_read_at INTEGER,
    revoked_at INTEGER,
    revoked_by INTEGER REFERENCES users(id),
    revoked_reason TEXT,
    UNIQUE (type, registration_id),
    UNIQUE (type, reservation_item_id),
    CHECK (
        (type = 'ABSENCE' AND registration_id IS NOT NULL AND reservation_item_id IS NULL AND damage_report_id IS NULL)
        OR (type = 'OVERDUE' AND registration_id IS NULL AND reservation_item_id IS NOT NULL AND damage_report_id IS NULL)
        OR (type = 'DAMAGE' AND registration_id IS NULL AND reservation_item_id IS NOT NULL AND damage_report_id IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS violation_user_events ON violations(user_id, event_at, id);

CREATE TABLE IF NOT EXISTS restrictions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    starts_at INTEGER NOT NULL,
    ends_at INTEGER NOT NULL CHECK (ends_at > starts_at),
    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'EXPIRED', 'RELEASED')),
    closed_at INTEGER,
    closure_reason TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_restriction ON restrictions(user_id) WHERE status = 'ACTIVE';

CREATE TABLE IF NOT EXISTS restriction_basis (
    restriction_id INTEGER NOT NULL REFERENCES restrictions(id),
    rank_no INTEGER NOT NULL CHECK (rank_no BETWEEN 1 AND 3),
    violation_id INTEGER NOT NULL UNIQUE REFERENCES violations(id),
    PRIMARY KEY (restriction_id, rank_no)
);

CREATE TABLE IF NOT EXISTS appeals (
    id INTEGER PRIMARY KEY,
    violation_id INTEGER NOT NULL REFERENCES violations(id),
    submitted_at INTEGER NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'UPHELD', 'REJECTED', 'CLOSED')),
    decided_by INTEGER REFERENCES users(id),
    decided_at INTEGER,
    decision_reason TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS one_pending_appeal ON appeals(violation_id) WHERE status = 'PENDING';

CREATE TABLE IF NOT EXISTS appeal_evidence (
    id INTEGER PRIMARY KEY,
    appeal_id INTEGER NOT NULL REFERENCES appeals(id),
    storage_key TEXT NOT NULL UNIQUE,
    media_type TEXT NOT NULL CHECK (media_type IN ('image/jpeg', 'image/png')),
    size_bytes INTEGER NOT NULL CHECK (size_bytes BETWEEN 1 AND 5242880),
    added_at INTEGER NOT NULL
);
