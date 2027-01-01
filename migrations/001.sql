CREATE TABLE customers (
    id text PRIMARY KEY, source text NOT NULL, tenure int,
    monthly numeric(12,2), total numeric(14,2), contract text, internet text,
    churn boolean, country text, synthetic boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE sales (
    id text PRIMARY KEY, customer_id text NOT NULL REFERENCES customers(id),
    invoice text NOT NULL, sku text NOT NULL, sold_at timestamp NOT NULL,
    quantity int NOT NULL, price numeric(12,2) NOT NULL, country text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX sales_customer_date ON sales(customer_id, sold_at);
CREATE TABLE employees (
    id text PRIMARY KEY, department text NOT NULL, role text NOT NULL,
    synthetic boolean NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE tickets (
    id text PRIMARY KEY, customer_id text REFERENCES customers(id),
    assignee text REFERENCES employees(id), body_redacted text NOT NULL,
    category text, intent text, priority text, sentiment text,
    synthetic boolean NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX tickets_assignee ON tickets(assignee);
CREATE TABLE crm (
    customer_id text PRIMARY KEY REFERENCES customers(id),
    status text NOT NULL CHECK (status IN ('new','review','contacted')),
    version int NOT NULL DEFAULT 0 CHECK (version >= 0),
    updated_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE sessions (
    id uuid PRIMARY KEY, owner text NOT NULL, updated_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX sessions_owner_updated ON sessions(owner, updated_at);
CREATE TABLE messages (
    id uuid PRIMARY KEY, session_id uuid NOT NULL REFERENCES sessions(id),
    seq bigint NOT NULL, role text NOT NULL, content_redacted text NOT NULL,
    citations jsonb NOT NULL, complete boolean NOT NULL, UNIQUE(session_id, seq),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE summaries (
    session_id uuid REFERENCES sessions(id), through_seq bigint,
    text_redacted text NOT NULL, PRIMARY KEY(session_id, through_seq),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE runs (
    id uuid PRIMARY KEY, owner text NOT NULL, session_id uuid REFERENCES sessions(id),
    goal_redacted text NOT NULL, state text NOT NULL CHECK (state IN
        ('running','pending','resumable','complete','cancelled','limited','failed')),
    steps int NOT NULL CHECK (steps BETWEEN 0 AND 15),
    max_tokens int NOT NULL CHECK (max_tokens >= 0),
    max_usd numeric(14,8) NOT NULL CHECK (max_usd >= 0 AND max_usd <> 'NaN'),
    report text, updated_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX runs_owner_updated ON runs(owner, updated_at);
CREATE TABLE steps (
    run_id uuid REFERENCES runs(id), n int CHECK (n BETWEEN 1 AND 15),
    tool text NOT NULL, args_redacted jsonb NOT NULL, outcome jsonb NOT NULL,
    public_reason text NOT NULL, PRIMARY KEY(run_id, n),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE pending_action (
    id uuid PRIMARY KEY, run_id uuid NOT NULL, n int NOT NULL,
    FOREIGN KEY (run_id, n) REFERENCES steps(run_id, n), UNIQUE(run_id, n),
    tool text NOT NULL CHECK (tool IN ('send_email','update_crm')),
    payload jsonb NOT NULL, payload_hash text NOT NULL,
    state text NOT NULL CHECK (state IN ('pending','approved','rejected','expired')),
    expires_at timestamptz NOT NULL, reviewer text, decided_at timestamptz,
    receipt jsonb, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX actions_state_expiry ON pending_action(state, expires_at);
CREATE UNIQUE INDEX one_pending_per_run ON pending_action(run_id) WHERE state = 'pending';
CREATE TABLE mock_outbox (
    action_id uuid PRIMARY KEY REFERENCES pending_action(id),
    recipient_alias text NOT NULL, subject text NOT NULL, body_redacted text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE audit (
    id uuid PRIMARY KEY, request_id uuid NOT NULL, actor text NOT NULL,
    event text NOT NULL, resource_id text, outcome text NOT NULL,
    details_redacted jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_request_created ON audit(request_id, created_at);
CREATE TABLE usage (
    id uuid PRIMARY KEY, request_id uuid NOT NULL, run_id uuid REFERENCES runs(id),
    provider text NOT NULL, model text NOT NULL, attempt int NOT NULL,
    input_tokens int NOT NULL CHECK (input_tokens >= 0),
    output_tokens int NOT NULL CHECK (output_tokens >= 0), estimated boolean NOT NULL,
    cost_usd numeric(14,8) NOT NULL CHECK (cost_usd >= 0 AND cost_usd <> 'NaN'),
    price_version text NOT NULL, state text NOT NULL CHECK (state IN
        ('reserved','reconciled','failed','uncertain')),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX usage_run_created ON usage(run_id, created_at);
CREATE TABLE documents (
    id uuid PRIMARY KEY, generation text NOT NULL, filename text NOT NULL,
    sha256 text NOT NULL, effective_date date NOT NULL, acl text NOT NULL,
    UNIQUE(generation, sha256), UNIQUE(generation, filename),
    created_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON audit FROM PUBLIC, yoho_app;
GRANT INSERT, SELECT ON audit TO yoho_app;
GRANT SELECT ON schema_migrations TO yoho_app;
