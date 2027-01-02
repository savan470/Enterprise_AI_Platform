GRANT SELECT (id) ON customers TO yoho_app;
GRANT SELECT (customer_id, quantity, price, sold_at) ON sales TO yoho_app;
GRANT SELECT, INSERT ON runs, steps, pending_action TO yoho_app;
GRANT UPDATE (steps, state, updated_at, report) ON runs TO yoho_app;
GRANT UPDATE (outcome) ON steps TO yoho_app;
GRANT UPDATE (state, reviewer, decided_at, receipt) ON pending_action TO yoho_app;
GRANT INSERT ON mock_outbox TO yoho_app;
GRANT SELECT (action_id) ON mock_outbox TO yoho_app;
GRANT SELECT, UPDATE (status, version, updated_at) ON crm TO yoho_app;
