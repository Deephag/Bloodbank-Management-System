import sqlite3
import os
from datetime import datetime
from flask import Flask, request, jsonify, session, render_template
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'super_secret_bloodbank_key_for_college_project'
DB_NAME = 'bloodbank.db'


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Users Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, phone TEXT,
        city TEXT, blood_group TEXT, registration_date TEXT
    )''')
    
    # 2. Admins Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )''')
    
    # 3. Blood Requests Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS blood_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
        name TEXT, blood_group TEXT, units INTEGER, hospital TEXT,
        city TEXT, phone TEXT, emergency_level TEXT, request_date TEXT,
        status TEXT DEFAULT 'Pending'
    )''')
    
    # 4. Donation Requests Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS donation_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
        name TEXT, blood_group TEXT, units INTEGER, last_donation_date TEXT,
        city TEXT, phone TEXT, health_status TEXT, request_date TEXT,
        status TEXT DEFAULT 'Pending'
    )''')
    
    # 5. Blood Stock Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS blood_stock (
        blood_group TEXT PRIMARY KEY, units INTEGER DEFAULT 0
    )''')
    
    # 6. Admin Actions Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS admin_actions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER,
        admin_name TEXT, action_description TEXT, timestamp TEXT
    )''')
    
    blood_groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
    cursor.execute('SELECT COUNT(*) FROM blood_stock')
    if cursor.fetchone()[0] == 0:
        for bg in blood_groups:
            cursor.execute('INSERT INTO blood_stock (blood_group, units) VALUES (?, ?)', (bg, 15))
            
    cursor.execute('SELECT COUNT(*) FROM admins')
    if cursor.fetchone()[0] == 0:
        hashed_pw = generate_password_hash('admin123')
        cursor.execute('INSERT INTO admins (name, email, password_hash) VALUES (?, ?, ?)',
                       ('System Admin', 'admin@bloodbank.com', hashed_pw))

    conn.commit()
    conn.close()

def log_admin_action(admin_id, admin_name, description):
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('INSERT INTO admin_actions (admin_id, admin_name, action_description, timestamp) VALUES (?, ?, ?, ?)',
                   (admin_id, admin_name, description, timestamp))
    conn.commit()
    conn.close()



@app.route('/')
def index():
    # Serves the main single-page application frontend
    return render_template('index.html')


@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    phone, city, blood_group = data.get('phone'), data.get('city'), data.get('blood_group')
    
    if not all([name, email, password]):
        return jsonify({'error': 'Name, email, and password are required'}), 400
        
    hashed_pw = generate_password_hash(password)
    registration_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO users (name, email, password_hash, phone, city, blood_group, registration_date) 
                          VALUES (?, ?, ?, ?, ?, ?, ?)''', 
                       (name, email, hashed_pw, phone, city, blood_group, registration_date))
        conn.commit()
        return jsonify({'message': 'Registration successful!'})
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Email already exists.'}), 400
    finally:
        conn.close()

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    email, password, role = data.get('email'), data.get('password'), data.get('role')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if role == 'admin':
        cursor.execute('SELECT * FROM admins WHERE email = ?', (email,))
    else:
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        
    user = cursor.fetchone()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['id']
        session['name'] = user['name']
        session['role'] = role
        return jsonify({'message': 'Login successful', 'user': {'id': user['id'], 'name': user['name'], 'role': role}})
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'})

@app.route('/api/auth/me', methods=['GET'])
def get_current_user():
    if 'user_id' in session:
        return jsonify({'user': {'id': session['user_id'], 'name': session['name'], 'role': session['role']}})
    return jsonify({'user': None})


@app.route('/api/user/request_blood', methods=['POST'])
def request_blood():
    if session.get('role') != 'user': return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    request_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO blood_requests 
        (user_id, name, blood_group, units, hospital, city, phone, emergency_level, request_date) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (session['user_id'], data['name'], data['blood_group'], data['units'], 
         data['hospital'], data['city'], data['phone'], data['emergency_level'], request_date))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Blood request submitted successfully'})

@app.route('/api/user/donate_blood', methods=['POST'])
def donate_blood():
    if session.get('role') != 'user': return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    request_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO donation_requests 
        (user_id, name, blood_group, units, last_donation_date, city, phone, health_status, request_date) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (session['user_id'], data['name'], data['blood_group'], data['units'], 
         data['last_donation_date'], data['city'], data['phone'], data['health_status'], request_date))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Donation request submitted successfully'})

@app.route('/api/user/history', methods=['GET'])
def user_history():
    if session.get('role') != 'user': return jsonify({'error': 'Unauthorized'}), 403
    user_id = session['user_id']
    conn = get_db_connection()
    
    blood_requests = conn.execute('SELECT * FROM blood_requests WHERE user_id = ? ORDER BY id DESC', (user_id,)).fetchall()
    donation_requests = conn.execute('SELECT * FROM donation_requests WHERE user_id = ? ORDER BY id DESC', (user_id,)).fetchall()
    conn.close()
    
    return jsonify({
        'blood_requests': [dict(r) for r in blood_requests],
        'donation_requests': [dict(r) for r in donation_requests]
    })

@app.route('/api/admin/dashboard_data', methods=['GET'])
def admin_dashboard_data():
    if session.get('role') != 'admin': return jsonify({'error': 'Unauthorized'}), 403
    conn = get_db_connection()
    
    stock = conn.execute('SELECT * FROM blood_stock').fetchall()
    b_requests = conn.execute('SELECT * FROM blood_requests ORDER BY id DESC').fetchall()
    d_requests = conn.execute('SELECT * FROM donation_requests ORDER BY id DESC').fetchall()
    users = conn.execute('SELECT id, name, email, phone, blood_group, city FROM users').fetchall()
    actions = conn.execute('SELECT * FROM admin_actions ORDER BY id DESC LIMIT 50').fetchall()
    
    conn.close()
    return jsonify({
        'stock': [dict(s) for s in stock],
        'blood_requests': [dict(r) for r in b_requests],
        'donation_requests': [dict(r) for r in d_requests],
        'users': [dict(u) for u in users],
        'actions': [dict(a) for a in actions]
    })

@app.route('/api/admin/handle_request', methods=['POST'])
def handle_request():
    if session.get('role') != 'admin': return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    req_id = data['id']
    req_type = data['type'] # 'blood' or 'donation'
    action = data['action'] # 'Approved' or 'Rejected'
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if req_type == 'blood':
        cursor.execute('SELECT blood_group, units FROM blood_requests WHERE id = ?', (req_id,))
        req = cursor.fetchone()
        if action == 'Approved':
            cursor.execute('SELECT units FROM blood_stock WHERE blood_group = ?', (req['blood_group'],))
            current_stock = cursor.fetchone()['units']
            if current_stock < req['units']:
                conn.close()
                return jsonify({'error': f'Insufficient stock for {req["blood_group"]}'}), 400
            cursor.execute('UPDATE blood_stock SET units = units - ? WHERE blood_group = ?', (req['units'], req['blood_group']))
            
        cursor.execute('UPDATE blood_requests SET status = ? WHERE id = ?', (action, req_id))
        log_desc = f"{action} Blood Request #{req_id} for {req['units']} units of {req['blood_group']}"
        
    elif req_type == 'donation':
        cursor.execute('SELECT blood_group, units FROM donation_requests WHERE id = ?', (req_id,))
        req = cursor.fetchone()
        if action == 'Approved':
            cursor.execute('UPDATE blood_stock SET units = units + ? WHERE blood_group = ?', (req['units'], req['blood_group']))
            
        cursor.execute('UPDATE donation_requests SET status = ? WHERE id = ?', (action, req_id))
        log_desc = f"{action} Donation Request #{req_id} adding {req['units']} units of {req['blood_group']}"

    conn.commit()
    conn.close()
    
    log_admin_action(session['user_id'], session['name'], log_desc)
    return jsonify({'message': f'Request {action.lower()} successfully'})

@app.route('/api/admin/update_stock', methods=['POST'])
def update_stock():
    if session.get('role') != 'admin': return jsonify({'error': 'Unauthorized'}), 403
    data = request.json
    blood_group = data['blood_group']
    units_to_add = int(data['units']) # Can be negative
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE blood_stock SET units = units + ? WHERE blood_group = ?', (units_to_add, blood_group))
    conn.commit()
    conn.close()
    
    action_type = "Added" if units_to_add > 0 else "Removed"
    log_admin_action(session['user_id'], session['name'], f"Manually {action_type} {abs(units_to_add)} units to/from {blood_group} stock")
    
    return jsonify({'message': 'Stock updated successfully'})

if __name__ == '__main__':
    if not os.path.exists('templates'):
        os.makedirs('templates')
    init_db()
    app.run(debug=True, port=5000)