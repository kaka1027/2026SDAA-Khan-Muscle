CREATE TABLE IF NOT EXISTS equipment_types (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS equipment_instances (
    id INTEGER PRIMARY KEY,
    leader_id INTEGER NOT NULL REFERENCES users(id),
    current_approved_version_id INTEGER REFERENCES equipment_profile_versions(id),
    current_asset_no TEXT UNIQUE,
    status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','ACTIVE','MAINTENANCE','RETIRED')),
    locked INTEGER NOT NULL DEFAULT 0 CHECK (locked IN (0, 1)),
    locked_by INTEGER REFERENCES users(id),
    locked_at INTEGER,
    lock_reason TEXT,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS equipment_profile_versions (
    id INTEGER PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipment_instances(id),
    version_no INTEGER NOT NULL CHECK (version_no > 0),
    type_id INTEGER NOT NULL REFERENCES equipment_types(id),
    asset_no TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    handover_location TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('DRAFT','PENDING','APPROVED','REJECTED','CLOSED')),
    created_by INTEGER NOT NULL REFERENCES users(id),
    created_at INTEGER NOT NULL,
    UNIQUE (equipment_id, version_no)
);

CREATE TABLE IF NOT EXISTS equipment_service_windows (
    id INTEGER PRIMARY KEY,
    profile_version_id INTEGER NOT NULL REFERENCES equipment_profile_versions(id),
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 1 AND 7),
    opens_minute INTEGER NOT NULL CHECK (opens_minute BETWEEN 0 AND 1439),
    closes_minute INTEGER NOT NULL CHECK (closes_minute BETWEEN 1 AND 1440),
    CHECK (opens_minute < closes_minute)
);

CREATE TABLE IF NOT EXISTS equipment_reviews (
    id INTEGER PRIMARY KEY,
    profile_version_id INTEGER NOT NULL REFERENCES equipment_profile_versions(id),
    submitted_by INTEGER NOT NULL REFERENCES users(id),
    submitted_at INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING','APPROVED','REJECTED','CLOSED')),
    reviewed_by INTEGER REFERENCES users(id),
    reviewed_at INTEGER,
    decision_reason TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS one_equipment_pending_version
    ON equipment_profile_versions(equipment_id) WHERE status = 'PENDING';

CREATE TABLE IF NOT EXISTS settings_versions (
    id INTEGER PRIMARY KEY,
    setting_key TEXT NOT NULL,
    version_no INTEGER NOT NULL CHECK (version_no > 0),
    integer_value INTEGER NOT NULL CHECK (integer_value > 0),
    changed_by INTEGER REFERENCES users(id),
    effective_at INTEGER NOT NULL,
    superseded_at INTEGER,
    UNIQUE (setting_key, version_no)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_current_equipment_setting
    ON settings_versions(setting_key) WHERE superseded_at IS NULL;

CREATE TABLE IF NOT EXISTS reservation_orders (
    id INTEGER PRIMARY KEY,
    borrower_id INTEGER NOT NULL REFERENCES users(id),
    registration_id INTEGER REFERENCES registrations(id),
    limit_version_id INTEGER REFERENCES settings_versions(id),
    request_key TEXT NOT NULL,
    request_digest TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    UNIQUE (borrower_id, request_key)
);

CREATE TABLE IF NOT EXISTS reservation_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES reservation_orders(id),
    equipment_id INTEGER NOT NULL REFERENCES equipment_instances(id),
    profile_version_id INTEGER NOT NULL REFERENCES equipment_profile_versions(id),
    pickup_at INTEGER NOT NULL,
    due_at INTEGER NOT NULL CHECK (due_at > pickup_at),
    status TEXT NOT NULL CHECK (status IN ('PENDING_PICKUP','BORROWED','OVERDUE_NOT_RETURNED','COMPLETED','CANCELLED')),
    occupancy_released_at INTEGER,
    status_changed_at INTEGER NOT NULL,
    exception_code TEXT,
    exception_marked_at INTEGER,
    cancelled_by INTEGER REFERENCES users(id),
    cancellation_reason TEXT,
    UNIQUE (order_id, equipment_id)
);
CREATE INDEX IF NOT EXISTS equipment_reservation_lookup
    ON reservation_items(equipment_id, status, pickup_at, due_at);

CREATE TABLE IF NOT EXISTS handover_records (
    id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL UNIQUE REFERENCES reservation_items(id),
    borrowed_by INTEGER NOT NULL REFERENCES users(id),
    borrowed_at INTEGER NOT NULL,
    actual_returned_at INTEGER,
    return_recorded_by INTEGER REFERENCES users(id),
    returned_recorded_at INTEGER,
    accepted_by INTEGER REFERENCES users(id),
    acceptance_completed_at INTEGER,
    condition_code TEXT CHECK (condition_code IN ('INTACT','DAMAGED')),
    condition_notes TEXT,
    CHECK (actual_returned_at IS NULL OR actual_returned_at BETWEEN borrowed_at AND returned_recorded_at),
    CHECK (acceptance_completed_at IS NULL OR acceptance_completed_at >= actual_returned_at)
);

CREATE TABLE IF NOT EXISTS equipment_substitutions (
    id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES reservation_items(id),
    from_equipment_id INTEGER NOT NULL REFERENCES equipment_instances(id),
    to_equipment_id INTEGER NOT NULL REFERENCES equipment_instances(id),
    from_profile_version_id INTEGER NOT NULL REFERENCES equipment_profile_versions(id),
    to_profile_version_id INTEGER NOT NULL REFERENCES equipment_profile_versions(id),
    approved_by INTEGER NOT NULL REFERENCES users(id),
    consented_at INTEGER NOT NULL,
    consent_reference TEXT NOT NULL,
    changed_at INTEGER NOT NULL,
    reason TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS damage_reports (
    id INTEGER PRIMARY KEY,
    equipment_id INTEGER NOT NULL REFERENCES equipment_instances(id),
    handover_id INTEGER REFERENCES handover_records(id),
    reported_by INTEGER NOT NULL REFERENCES users(id),
    reported_at INTEGER NOT NULL,
    description TEXT NOT NULL CHECK (length(trim(description)) > 0),
    discovered_at INTEGER NOT NULL
);
