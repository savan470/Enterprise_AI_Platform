GRANT SELECT, INSERT ON documents, sessions, messages, summaries TO yoho_app;
GRANT UPDATE (generation) ON documents TO yoho_app;
GRANT UPDATE (updated_at) ON sessions TO yoho_app;
GRANT UPDATE (complete) ON messages TO yoho_app;
