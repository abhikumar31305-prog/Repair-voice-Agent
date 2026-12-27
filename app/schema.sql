DROP TABLE IF EXISTS human_queue, schedule, call_responses, waiting_list, visits, technicians, customers CASCADE;

CREATE TABLE customers (
  customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
  do_not_call BOOLEAN NOT NULL DEFAULT FALSE);

CREATE TABLE technicians (technician_id TEXT PRIMARY KEY, name TEXT NOT NULL);

CREATE TABLE visits (
  visit_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
  appliance TEXT NOT NULL, visit_date DATE NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('booking','waiting_list')),
  status TEXT NOT NULL DEFAULT 'pending');

CREATE TABLE waiting_list (
  visit_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
  appliance TEXT NOT NULL, preferred_slot TEXT, priority INT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'waiting');

CREATE TABLE call_responses (
  id BIGSERIAL PRIMARY KEY, visit_id TEXT NOT NULL REFERENCES visits,
  attempt INT NOT NULL, response TEXT NOT NULL, raw_input TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE TABLE schedule (
  id BIGSERIAL PRIMARY KEY, visit_id TEXT NOT NULL REFERENCES visits,
  technician_id TEXT NOT NULL REFERENCES technicians, visit_date DATE NOT NULL,
  slot TEXT NOT NULL CHECK (slot IN ('09-11','11-13','14-16','16-18')),
  status TEXT NOT NULL CHECK (status IN ('booked','confirmed','held','released')),
  reason TEXT NOT NULL);

-- The database, not the application, forbids double booking.
CREATE UNIQUE INDEX one_job_per_tech_slot ON schedule (technician_id, visit_date, slot)
  WHERE status <> 'released';
CREATE UNIQUE INDEX one_slot_per_visit ON schedule (visit_id) WHERE status <> 'released';

CREATE TABLE human_queue (
  visit_id TEXT PRIMARY KEY REFERENCES visits, priority TEXT NOT NULL, reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open', resolution TEXT);
