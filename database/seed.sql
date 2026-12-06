-- just a couple logins for when we test, could add more seed data if needed
-- WILL NEED TO HASH PASSWORDS TO ADD IN BEFORE TESTING
insert into users (username, email, password_hash, role) values
    ('demo_admin', 'admin@demo.test', '__HASH__', 'admin'),
    ('demo_fan', 'fan@demo.test', '__HASH__', 'patron');
 
