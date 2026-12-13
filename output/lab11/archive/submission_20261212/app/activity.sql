CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY,
    leader_id INTEGER NOT NULL REFERENCES users(id),
    source_activity_id INTEGER REFERENCES activities(id),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    route TEXT NOT NULL,
    meeting_location TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('EASY', 'MODERATE', 'HARD')),
    safety_notes TEXT NOT NULL,
    starts_at INTEGER NOT NULL,
    ends_at INTEGER NOT NULL CHECK (ends_at > starts_at),
    registration_deadline_at INTEGER NOT NULL CHECK (registration_deadline_at <= starts_at),
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    status TEXT NOT NULL CHECK (status IN ('DRAFT', 'PENDING_REVIEW', 'PUBLISHED', 'IN_PROGRESS', 'ENDED', 'CANCELLED')),
    first_published_at INTEGER,
    closed_at INTEGER,
    closed_by INTEGER REFERENCES users(id),
    terminated INTEGER NOT NULL DEFAULT 0 CHECK (terminated IN (0, 1)),
    closure_reason TEXT,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_reviews (
    id INTEGER PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities(id),
    submitted_by INTEGER NOT NULL REFERENCES users(id),
    submitted_at INTEGER NOT NULL,
    submitted_snapshot TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CLOSED')),
    reviewed_by INTEGER REFERENCES users(id),
    reviewed_at INTEGER,
    decision_reason TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS activity_review_pending ON activity_reviews(activity_id) WHERE status = 'PENDING';

CREATE TABLE IF NOT EXISTS capacity_change_requests (
    id INTEGER PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities(id),
    submitted_by INTEGER NOT NULL REFERENCES users(id),
    proposed_capacity INTEGER NOT NULL CHECK (proposed_capacity > 0),
    reason TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CLOSED')),
    submitted_at INTEGER NOT NULL,
    reviewed_by INTEGER REFERENCES users(id),
    reviewed_at INTEGER,
    decision_reason TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS activity_capacity_pending ON capacity_change_requests(activity_id) WHERE status = 'PENDING';

CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    status TEXT NOT NULL CHECK (status IN ('REGISTERED', 'CHECKED_IN', 'COMPLETED', 'CANCELLED', 'ACTIVITY_TERMINATED')),
    activity_terminated_at INTEGER,
    registered_at INTEGER NOT NULL,
    status_changed_at INTEGER NOT NULL,
    cancelled_at INTEGER,
    closed_by INTEGER REFERENCES users(id),
    closure_reason TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS registration_unique_active ON registrations(activity_id, user_id)
    WHERE status IN ('REGISTERED', 'CHECKED_IN', 'COMPLETED') AND cancelled_at IS NULL AND activity_terminated_at IS NULL;

CREATE TABLE IF NOT EXISTS attendance_records (
    id INTEGER PRIMARY KEY,
    registration_id INTEGER NOT NULL REFERENCES registrations(id),
    recorded_by INTEGER NOT NULL REFERENCES users(id),
    operation TEXT NOT NULL CHECK (operation IN ('CHECK_IN', 'COMPLETE', 'CORRECT', 'ABSENCE_EVIDENCE')),
    original_record_id INTEGER REFERENCES attendance_records(id),
    occurred_at INTEGER NOT NULL,
    recorded_at INTEGER NOT NULL,
    result_status TEXT,
    reason TEXT,
    evidence_reference TEXT
);

CREATE TABLE IF NOT EXISTS exception_requests (
    id INTEGER PRIMARY KEY,
    registration_id INTEGER NOT NULL REFERENCES registrations(id),
    submitted_at INTEGER NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CLOSED')),
    decided_by INTEGER REFERENCES users(id),
    decided_at INTEGER,
    decision_reason TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS exception_pending ON exception_requests(registration_id) WHERE status = 'PENDING';
