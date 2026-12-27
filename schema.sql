CREATE TABLE IF NOT EXISTS customers (
  id text PRIMARY KEY, name text NOT NULL, do_not_call boolean NOT NULL
);
CREATE TABLE IF NOT EXISTS technicians (name text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS visits (
  id text PRIMARY KEY, customer text REFERENCES customers, status text NOT NULL
);
CREATE TABLE IF NOT EXISTS waiting_list (
  position int PRIMARY KEY, visit text UNIQUE REFERENCES visits
);
CREATE TABLE IF NOT EXISTS responses (
  id uuid PRIMARY KEY, visit text REFERENCES visits, keypad text NOT NULL,
  decision text NOT NULL, reason text NOT NULL, logged_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS schedule (
  day date, tech text REFERENCES technicians, slot time, visit text NOT NULL REFERENCES visits,
  PRIMARY KEY(day, tech, slot), UNIQUE(day, visit)
);
