CREATE UNIQUE INDEX usage_request_attempt ON usage(request_id, attempt);
GRANT SELECT, INSERT ON usage TO yoho_app;
GRANT UPDATE (input_tokens, output_tokens, estimated, cost_usd, state) ON usage TO yoho_app;
