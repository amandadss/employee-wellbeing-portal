CREATE TABLE IF NOT EXISTS organizations (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS teams (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    organization_id integer NOT NULL REFERENCES organizations,
    name text NOT NULL,
    UNIQUE (organization_id, name),
    UNIQUE (organization_id, id)
);
CREATE TABLE IF NOT EXISTS users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email text UNIQUE NOT NULL,
    name text NOT NULL,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('EMPLOYEE','HR')),
    organization_id integer NOT NULL REFERENCES organizations,
    team_id integer,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (organization_id, team_id) REFERENCES teams (organization_id, id),
    CHECK ((role = 'EMPLOYEE') = (team_id IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS users_scope ON users(organization_id, team_id, role);
CREATE TABLE IF NOT EXISTS sessions (
    digest text PRIMARY KEY,
    owner integer NOT NULL REFERENCES users,
    expires timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS checkins (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id integer NOT NULL REFERENCES users,
    question_1 smallint CHECK (question_1 BETWEEN 0 AND 10),
    question_2 smallint CHECK (question_2 BETWEEN 0 AND 10),
    question_3 smallint CHECK (question_3 BETWEEN 0 AND 10),
    score numeric(4,1) CHECK (score BETWEEN 0 AND 100),
    status text NOT NULL CHECK (status IN ('DRAFT','SUBMITTED')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    submitted_at timestamptz,
    CHECK ((status='DRAFT' AND submitted_at IS NULL AND score IS NULL)
        OR (status='SUBMITTED' AND submitted_at IS NOT NULL AND score IS NOT NULL
        AND question_1 IS NOT NULL AND question_2 IS NOT NULL AND question_3 IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS one_draft ON checkins(employee_id) WHERE status='DRAFT';
CREATE INDEX IF NOT EXISTS latest ON checkins(employee_id, submitted_at DESC, id DESC)
    WHERE status='SUBMITTED';

CREATE OR REPLACE FUNCTION protect_submission() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status = 'SUBMITTED' THEN
        RAISE EXCEPTION 'Submitted check-ins are immutable';
    END IF;
    RETURN NEW;
END;
$$;
CREATE OR REPLACE TRIGGER immutable_submission BEFORE UPDATE ON checkins
    FOR EACH ROW EXECUTE FUNCTION protect_submission();
