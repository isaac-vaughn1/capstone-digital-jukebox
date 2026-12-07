-- demo data for local testing, every password is replaced with a hash by init_db() in db.py
insert into users (username, email, password_hash, role) values
    ('demo_admin', 'admin@demo.test', '__HASH__', 'admin'),
    ('demo_owner', 'owner@demo.test', '__HASH__', 'owner'),
    ('demo_fan', 'fan@demo.test', '__HASH__', 'patron');

-- an approved venue ready to start a session (venue_id == 1)
insert into venues (owner_id, name, status)
select user_id, 'Demo Bar', 'idle' from users where username = 'demo_owner';
