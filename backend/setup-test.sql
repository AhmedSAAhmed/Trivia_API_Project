\set ON_ERROR_STOP on

SELECT 'CREATE DATABASE trivia_test OWNER student ENCODING ''UTF-8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'trivia_test')
\gexec

GRANT CONNECT ON DATABASE trivia_test TO student;
