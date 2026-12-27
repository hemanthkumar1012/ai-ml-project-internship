CREATE SCHEMA IF NOT EXISTS repair_demo;
SET search_path TO repair_demo;
CREATE TABLE IF NOT EXISTS customers (
 id text PRIMARY KEY, name text NOT NULL, do_not_call boolean DEFAULT false
);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS hold_thread text;
CREATE TABLE IF NOT EXISTS technicians (name text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS visits (
 id text PRIMARY KEY, customer text NOT NULL REFERENCES customers, status text NOT NULL
);
CREATE TABLE IF NOT EXISTS waiting_list (
 position int PRIMARY KEY, visit text UNIQUE NOT NULL REFERENCES visits
);
CREATE TABLE IF NOT EXISTS schedule (
 technician text REFERENCES technicians, day date, slot time,
 visit text NOT NULL REFERENCES visits, PRIMARY KEY(technician,day,slot), UNIQUE(day,visit)
);
CREATE TABLE IF NOT EXISTS responses (
 id bigserial PRIMARY KEY, thread text, visit text REFERENCES visits, attempt int,
 keypad text, reply text, created timestamptz DEFAULT now(), UNIQUE(thread,attempt)
);
CREATE TABLE IF NOT EXISTS decisions (
 thread text PRIMARY KEY, visit text REFERENCES visits, action text, reason text,
 human boolean, resolution text, created timestamptz DEFAULT now()
);
