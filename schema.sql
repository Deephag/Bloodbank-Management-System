-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, 
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL, 
    phone TEXT,
    city TEXT, 
    blood_group TEXT, 
    registration_date TEXT
);

-- 2. Admins Table
CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, 
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);

-- 3. Blood Requests Table
CREATE TABLE IF NOT EXISTS blood_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT, 
    user_id INTEGER,
    name TEXT, 
    blood_group TEXT, 
    units INTEGER, 
    hospital TEXT,
    city TEXT, 
    phone TEXT, 
    emergency_level TEXT, 
    request_date TEXT,
    status TEXT DEFAULT 'Pending',
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- 4. Donation Requests Table
CREATE TABLE IF NOT EXISTS donation_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT, 
    user_id INTEGER,
    name TEXT, 
    blood_group TEXT, 
    units INTEGER, 
    last_donation_date TEXT,
    city TEXT, 
    phone TEXT, 
    health_status TEXT, 
    request_date TEXT,
    status TEXT DEFAULT 'Pending',
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- 5. Blood Stock Table
CREATE TABLE IF NOT EXISTS blood_stock (
    blood_group TEXT PRIMARY KEY, 
    units INTEGER DEFAULT 0
);

-- 6. Admin Actions Log Table
CREATE TABLE IF NOT EXISTS admin_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, 
    admin_id INTEGER,
    admin_name TEXT, 
    action_description TEXT, 
    timestamp TEXT,
    FOREIGN KEY(admin_id) REFERENCES admins(id)
);


