CREATE SCHEMA auth;
CREATE TABLE auth.users (id uuid PRIMARY KEY);

CREATE ROLE anon NOLOGIN;
CREATE ROLE authenticated NOLOGIN;

CREATE SCHEMA test_support;
CREATE TABLE test_support.disposable_database (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    purpose text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO test_support.disposable_database (purpose)
VALUES ('pet-adoption-disposable-test-database');
