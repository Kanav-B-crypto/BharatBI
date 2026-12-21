-- Read-only login for the AI assistant on TiDB Cloud.
-- Run once in the TiDB Cloud SQL Editor (or any MySQL client) as the admin user.
-- Replace PREFIX with the prefix of your admin username (the part before ".root"),
-- and use a strong password of your own. Do not commit the real password.
CREATE USER IF NOT EXISTS 'PREFIX.bharatbi_reader'@'%' IDENTIFIED BY 'choose-a-strong-password';
GRANT SELECT, SHOW VIEW ON bharatbi.* TO 'PREFIX.bharatbi_reader'@'%';
