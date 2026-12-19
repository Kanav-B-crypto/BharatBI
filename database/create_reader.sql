-- Read-only login for the AI assistant. Run once in MySQL Workbench as root.
-- Even if the AI wrote a harmful query, MySQL itself would refuse it.
CREATE USER IF NOT EXISTS 'bharatbi_reader'@'localhost' IDENTIFIED BY 'Reader@1234';
GRANT SELECT, SHOW VIEW ON bharatbi.* TO 'bharatbi_reader'@'localhost';
