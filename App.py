from flask import Flask, request, jsonify, render_template, redirect
from flask_cors import CORS
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity, create_access_token
from werkzeug.utils import secure_filename
import os
from datetime import timedelta

# ---------------- FLASK CONFIG ----------------
app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app, supports_credentials=True, resources={r"/*": {"origins": "*"}}, allow_headers=["Content-Type", "Authorization"], expose_headers=["Authorization"]) 

# JWT configuration
app.config['JWT_SECRET_KEY'] = 'wanaagtravel123'  # Change to strong secret
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=12)  # Extend session validity
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'
jwt = JWTManager(app)

# Helpful JWT error handlers
@jwt.unauthorized_loader
def jwt_missing(msg):
    return jsonify({'error': 'Missing or invalid Authorization header', 'details': msg}), 401

@jwt.invalid_token_loader
def jwt_invalid(msg):
    return jsonify({'error': 'Invalid token', 'details': msg}), 422

@jwt.expired_token_loader
def jwt_expired(header, payload):
    return jsonify({'error': 'Token expired'}), 401

@jwt.unauthorized_loader
def handle_missing_token(err):
    return jsonify({'error': 'Missing token', 'details': err}), 401

@jwt.invalid_token_loader
def handle_invalid_token(err):
    return jsonify({'error': 'Invalid token', 'details': err}), 401

@jwt.expired_token_loader
def handle_expired_token(jwt_header, jwt_payload):
    return jsonify({'error': 'Token expired', 'details': 'Please sign in again.'}), 401

# ---------------- MYSQL CONFIG ----------------
def get_db_connection():
    return mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="",  # your MySQL password
        database="wanaagtravel_db",
        port=3306
    )

# Ensure default user exists before app runs
DEFAULT_EMAIL = 'admin@wanaagtravel.com'
DEFAULT_USERNAME = 'admin'
DEFAULT_PASSWORD = 'Admin@123'  # This will be hashed

def ensure_default_user():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    # Create table if it doesn't exist (now includes extra fields)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) NOT NULL,
            email VARCHAR(255) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            first_name VARCHAR(100) DEFAULT NULL,
            last_name VARCHAR(100) DEFAULT NULL,
            photo_url VARCHAR(255) DEFAULT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)
    db.commit()
    # Check if default user exists
    cursor.execute("SELECT id FROM users WHERE email=%s", (DEFAULT_EMAIL,))
    user = cursor.fetchone()
    if not user:
        hashed = generate_password_hash(DEFAULT_PASSWORD)
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
            (DEFAULT_USERNAME, DEFAULT_EMAIL, hashed)
        )
        db.commit()
        print(f"Default user created: {DEFAULT_EMAIL} / {DEFAULT_PASSWORD}")
    cursor.close()
    db.close()

# New: ensure tickets table exists
def ensure_tickets_table():
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets (
            id INT AUTO_INCREMENT PRIMARY KEY,
            names VARCHAR(255) NOT NULL,
            route VARCHAR(255) NOT NULL,
            contact_person VARCHAR(255) DEFAULT NULL,
            pnr_ref VARCHAR(100) DEFAULT NULL,
            airline_fac_agency VARCHAR(255) DEFAULT NULL,
            net_fare DECIMAL(10,2) DEFAULT 0.00,
            paid DECIMAL(10,2) DEFAULT 0.00,
            cmm DECIMAL(10,2) DEFAULT 0.00,
            total_paid DECIMAL(10,2) DEFAULT 0.00,
            date_issue DATE DEFAULT NULL,
            date_departure DATE DEFAULT NULL,
            return_date DATE DEFAULT NULL,
            telephone VARCHAR(50) DEFAULT NULL,
            payment_status VARCHAR(50) DEFAULT 'Unpaid',
            created_by INT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX(created_at),
            CONSTRAINT fk_tickets_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
    )
    db.commit()
    cursor.close()
    db.close()

# New: ensure visas table exists
def ensure_visas_table():
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS visas (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_name VARCHAR(255) NOT NULL,
            country VARCHAR(100) NOT NULL,
            net_cost DECIMAL(10,2) DEFAULT 0.00,
            commission DECIMAL(10,2) DEFAULT 0.00,
            total_paid DECIMAL(10,2) DEFAULT 0.00,
            requested_date DATE DEFAULT NULL,
            payment_status VARCHAR(50) DEFAULT 'Unpaid',
            ref_no VARCHAR(100) DEFAULT NULL,
            contact_person_name VARCHAR(255) DEFAULT NULL,
            telephone VARCHAR(50) DEFAULT NULL,
            remarks TEXT,
            created_by INT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX(created_at),
            CONSTRAINT fk_visas_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
    )
    db.commit()
    cursor.close()
    db.close()

# New: ensure cargo table exists
def ensure_cargo_table():
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS cargo (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_name VARCHAR(255) NOT NULL,
            country VARCHAR(100) NOT NULL,
            net_cost DECIMAL(10,2) DEFAULT 0.00,
            commission DECIMAL(10,2) DEFAULT 0.00,
            total_paid DECIMAL(10,2) DEFAULT 0.00,
            requested_date DATE DEFAULT NULL,
            payment_status VARCHAR(50) DEFAULT 'Unpaid',
            ref_no VARCHAR(100) DEFAULT NULL,
            contact_person_name VARCHAR(255) DEFAULT NULL,
            telephone VARCHAR(50) DEFAULT NULL,
            remarks TEXT,
            created_by INT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX(created_at),
            CONSTRAINT fk_cargo_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
    )
    db.commit()
    cursor.close()
    db.close()

# New: ensure transport table exists
def ensure_transport_table():
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS transport (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_name VARCHAR(255) NOT NULL,
            agency_ref VARCHAR(255) DEFAULT NULL,
            pickup_point VARCHAR(255) DEFAULT NULL,
            dropoff_point VARCHAR(255) DEFAULT NULL,
            cost DECIMAL(10,2) DEFAULT 0.00,
            commission DECIMAL(10,2) DEFAULT 0.00,
            total DECIMAL(10,2) DEFAULT 0.00,
            date DATE DEFAULT NULL,
            telephone VARCHAR(50) DEFAULT NULL,
            vehicle VARCHAR(255) DEFAULT NULL,
            created_by INT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX(created_at),
            CONSTRAINT fk_transport_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
    )
    db.commit()
    cursor.close()
    db.close()

# New: ensure financial tables exist (expenses, investments, receivable_loans, received_loans)
def ensure_financial_tables():
    db = get_db_connection()
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                expense_date DATE DEFAULT NULL,
                category VARCHAR(100) DEFAULT NULL,
                description TEXT,
                quantity INT DEFAULT 1,
                amount DECIMAL(12,2) DEFAULT 0.00,
                created_by INT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX(created_at),
                CONSTRAINT fk_expenses_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        # Backward compatibility for expenses
        try: cursor.execute("ALTER TABLE expenses ADD COLUMN quantity INT DEFAULT 1")
        except Exception: pass
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS investments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                invest_date DATE DEFAULT NULL,
                name VARCHAR(255) NOT NULL,
                amount DECIMAL(12,2) DEFAULT 0.00,
                required_amount DECIMAL(12,2) DEFAULT 0.00,
                requested_company VARCHAR(255) DEFAULT NULL,
                amount_paid DECIMAL(12,2) DEFAULT 0.00,
                amount_remaining DECIMAL(12,2) DEFAULT 0.00,
                required_interest DECIMAL(6,2) DEFAULT 0.00,
                notes TEXT,
                created_by INT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX(created_at),
                CONSTRAINT fk_investments_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        # Backward compatibility: add columns if upgrading existing table
        try: cursor.execute("ALTER TABLE investments ADD COLUMN required_amount DECIMAL(12,2) DEFAULT 0.00")
        except Exception: pass
        try: cursor.execute("ALTER TABLE investments ADD COLUMN requested_company VARCHAR(255) DEFAULT NULL")
        except Exception: pass
        try: cursor.execute("ALTER TABLE investments ADD COLUMN amount_paid DECIMAL(12,2) DEFAULT 0.00")
        except Exception: pass
        try: cursor.execute("ALTER TABLE investments ADD COLUMN amount_remaining DECIMAL(12,2) DEFAULT 0.00")
        except Exception: pass
        try: cursor.execute("ALTER TABLE investments ADD COLUMN required_interest DECIMAL(6,2) DEFAULT 0.00")
        except Exception: pass
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS receivable_loans (
                id INT AUTO_INCREMENT PRIMARY KEY,
                issued_date DATE DEFAULT NULL,
                borrower VARCHAR(255) NOT NULL,
                amount DECIMAL(12,2) DEFAULT 0.00,
                due_date DATE DEFAULT NULL,
                status VARCHAR(50) DEFAULT 'Pending',
                notes TEXT,
                created_by INT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX(created_at),
                CONSTRAINT fk_receivable_loans_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS received_loans (
                id INT AUTO_INCREMENT PRIMARY KEY,
                received_date DATE DEFAULT NULL,
                lender VARCHAR(255) NOT NULL,
                amount DECIMAL(12,2) DEFAULT 0.00,
                due_date DATE DEFAULT NULL,
                interest_rate DECIMAL(5,2) DEFAULT 0.00,
                status VARCHAR(50) DEFAULT 'Active',
                notes TEXT,
                created_by INT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX(created_at),
                CONSTRAINT fk_received_loans_user FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
        db.commit()
    finally:
        cursor.close(); db.close()

# ---------------- FRONTEND ROUTE ----------------
@app.before_request
def enforce_canonical_host():
    try:
        host = (request.host or '')
        # If host already canonical or is CLI/testing, do nothing
        if host.startswith('127.0.0.1:5000') or host.startswith('localhost:5000'):
            return None
        # Redirect any other host (e.g., ::1, machine name) to 127.0.0.1:5000 preserving path and query
        target = f"http://127.0.0.1:5000{request.full_path}"
        # Flask's request.full_path always ends with '?' when no query; strip trailing '?'
        if target.endswith('?'):
            target = target[:-1]
        return redirect(target, code=302)
    except Exception:
        # Fail-open: never block request if something goes wrong here
        return None

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/dashboard.html')
def dashboard_html():
    return render_template('dashboard.html')

# ---------------- API ROUTES ----------------

# Fixed Signin Route
@app.route('/api/signin', methods=['POST'])
def signin():
    # Accept both JSON and form submissions
    data = request.get_json(silent=True) or {}
    email = (request.form.get('email') or data.get('email') or '').strip().lower()
    password = (request.form.get('password') or data.get('password') or '').strip()

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE LOWER(email)=%s", (email,))
    user = cursor.fetchone()

    # If user not found but default creds provided, ensure user exists then reload
    if not user and email == DEFAULT_EMAIL and password == DEFAULT_PASSWORD:
        try:
            print("[signin] Default admin not found. Creating...")
            cursor.close()
            db.close()
            ensure_default_user()
            db = get_db_connection()
            cursor = db.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE LOWER(email)=%s", (email,))
            user = cursor.fetchone()
        except Exception as e:
            try:
                cursor.close()
                db.close()
            except Exception:
                pass
            return jsonify({'error': f'Init admin failed: {str(e)}'}), 500

    # If user exists but password mismatch and default creds used, reset the password hash
    if user and email == DEFAULT_EMAIL and password == DEFAULT_PASSWORD and not check_password_hash(user['password_hash'], password):
        print("[signin] Resetting default admin password hash to known default.")
        cursor2 = db.cursor()
        cursor2.execute("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(DEFAULT_PASSWORD), user['id']))
        db.commit()
        cursor2.close()
        # Reload user
        cursor.execute("SELECT * FROM users WHERE id=%s", (user['id'],))
        user = cursor.fetchone()

    cursor.close()
    db.close()

    if not user:
        return jsonify({'error': 'Incorrect email or password'}), 401

    if not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Incorrect email or password'}), 401

    # Some JWT backends require `sub` (subject) to be a string. Cast ID to str.
    access_token = create_access_token(identity=str(user['id']))
    return jsonify({
        'message': 'Login successful',
        'user': user['username'],
        'token': access_token
    }), 200

@app.route('/api/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = int(get_jwt_identity())
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id=%s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    db.close()

    return jsonify({
        'firstName': user.get('first_name', ''),
        'lastName': user.get('last_name', ''),
        'email': user.get('email', ''),
        'photoUrl': user.get('photo_url', '')
    })

@app.route('/api/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    data = request.json
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("UPDATE users SET first_name=%s, last_name=%s, email=%s WHERE id=%s",
                   (data.get('firstName', ''), data.get('lastName', ''), data.get('email', ''), user_id))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'firstName': data.get('firstName', ''),
                    'lastName': data.get('lastName', ''),
                    'email': data.get('email', '')})

@app.route('/api/profile/photo', methods=['POST'])
@jwt_required()
def upload_photo():
    user_id = int(get_jwt_identity())
    if 'photo' not in request.files:
        return jsonify({'error': 'No file'}), 400
    file = request.files['photo']
    filename = secure_filename(file.filename)
    filepath = os.path.join('static/profile_photos', filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    file.save(filepath)

    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("UPDATE users SET photo_url=%s WHERE id=%s", ('/' + filepath, user_id))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'photoUrl': '/' + filepath})

@app.route('/api/profile/password', methods=['PUT'])
@jwt_required()
def change_password():
    user_id = int(get_jwt_identity())
    data = request.json
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT password_hash FROM users WHERE id=%s", (user_id,))
    user = cursor.fetchone()
    if not check_password_hash(user['password_hash'], data['currentPassword']):
        cursor.close()
        db.close()
        return jsonify({'success': False, 'message': 'Current password incorrect'}), 400
    new_password = generate_password_hash(data['newPassword'])
    cursor.execute("UPDATE users SET password_hash=%s WHERE id=%s", (new_password, user_id))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({'success': True})

@app.route('/upload', methods=['POST'])
@jwt_required()
def upload_image():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400
    image = request.files['image']
    filename = secure_filename(image.filename)
    filepath = os.path.join('static/uploads', filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    image.save(filepath)
    prediction = 'Positive'
    confidence = 0.95
    return jsonify({'prediction': prediction, 'confidence': confidence})

@app.route('/api/health', methods=['GET'])
def health():
    try:
        db = get_db_connection()
        db.ping(reconnect=True, attempts=1, delay=0)
        db.close()
        return jsonify({'status': 'ok'}), 200
    except Exception as e:
        return jsonify({'status': 'db_error', 'details': str(e)}), 500

# New: Tickets API
@app.route('/api/tickets', methods=['GET'])
@jwt_required()
def list_tickets():
    user_id = int(get_jwt_identity())
    q = request.args.get('q', '').strip().lower()
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    if q:
        like = f"%{q}%"
        cursor.execute(
            """
            SELECT * FROM tickets
            WHERE LOWER(names) LIKE %s OR LOWER(route) LIKE %s OR LOWER(airline_fac_agency) LIKE %s OR LOWER(pnr_ref) LIKE %s
            ORDER BY created_at DESC
            """,
            (like, like, like, like)
        )
    else:
        cursor.execute("SELECT * FROM tickets ORDER BY created_at DESC")
    rows = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({'tickets': rows})

@app.route('/api/tickets', methods=['POST'])
@jwt_required()
def create_ticket():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400
    # Extract fields with defaults
    try:
        names = (data.get('names') or '').strip()
        route = (data.get('route') or '').strip()
        contact = (data.get('contact') or '').strip()
        pnr_ref = (data.get('pnr') or '').strip()
        airline = (data.get('airline') or '').strip()
        net_fare = float(data.get('netFare') or 0)
        paid = float(data.get('paid') or 0)
        cmm = float(data.get('cmm') or 0)
        total_paid = paid + cmm
        date_issue = (data.get('dateIssue') or None) or None
        date_departure = (data.get('dateDeparture') or None) or None
        return_date = (data.get('returnDate') or None) or None
        phone = (data.get('phone') or '').strip()
        status = (data.get('status') or 'Unpaid').strip() or 'Unpaid'
    except Exception as e:
        return jsonify({'error': 'Invalid field types', 'details': str(e)}), 400

    if not names or not route:
        return jsonify({'error': 'names and route are required'}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            INSERT INTO tickets
            (names, route, contact_person, pnr_ref, airline_fac_agency, net_fare, paid, cmm, total_paid, date_issue, date_departure, return_date, telephone, payment_status, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (names, route, contact, pnr_ref, airline, net_fare, paid, cmm, total_paid, to_date(date_issue), to_date(date_departure), to_date(return_date), phone, status, user_id)
        )
        db.commit()
        ticket_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM tickets WHERE id=%s", (ticket_id,))
        row = cursor2.fetchone()
        cursor2.close()
        db.close()
        return jsonify({'success': True, 'ticket': row}), 201
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        return jsonify({'error': 'DB error while saving ticket', 'details': str(e)}), 500

# New: Visas API (Create)
@app.route('/api/visas', methods=['POST'])
@jwt_required()
def create_visa():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    try:
        customer_name = (data.get('customerName') or '').strip()
        country = (data.get('country') or '').strip()
        net_cost = float(data.get('netCost') or 0)
        commission = float(data.get('commission') or 0)
        total_paid = float(data.get('totalPaid') or (net_cost + commission))
        requested_date = to_date(data.get('requestedDate'))
        payment_status = (data.get('paymentStatus') or 'Unpaid').strip() or 'Unpaid'
        ref_no = (data.get('refNo') or '').strip()
        contact_person_name = (data.get('contactPersonName') or '').strip()
        telephone = (data.get('telephone') or '').strip()
        remarks = data.get('remarks')
    except Exception as e:
        return jsonify({'error': 'Invalid field types', 'details': str(e)}), 400

    if not customer_name or not country:
        return jsonify({'error': 'customerName and country are required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            INSERT INTO visas
            (customer_name, country, net_cost, commission, total_paid, requested_date, payment_status, ref_no, contact_person_name, telephone, remarks, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (customer_name, country, net_cost, commission, total_paid, requested_date, payment_status, ref_no, contact_person_name, telephone, remarks, user_id)
        )
        db.commit()
        visa_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM visas WHERE id=%s", (visa_id,))
        row = cursor2.fetchone()
        cursor2.close()
        db.close()
        return jsonify({'success': True, 'visa': row}), 201
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        return jsonify({'error': 'DB error while saving visa', 'details': str(e)}), 500

# New: Cargo API (Create)
@app.route('/api/cargo', methods=['POST'])
@jwt_required()
def create_cargo():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    try:
        customer_name = (data.get('customerName') or '').strip()
        country = (data.get('country') or '').strip()
        net_cost = float(data.get('netCost') or 0)
        commission = float(data.get('commission') or 0)
        total_paid = float(data.get('totalPaid') or (net_cost + commission))
        requested_date = to_date(data.get('requestedDate'))
        payment_status = (data.get('paymentStatus') or 'Unpaid').strip() or 'Unpaid'
        ref_no = (data.get('refNo') or '').strip()
        contact_person_name = (data.get('contactPersonName') or '').strip()
        telephone = (data.get('telephone') or '').strip()
        remarks = data.get('remarks')
    except Exception as e:
        return jsonify({'error': 'Invalid field types', 'details': str(e)}), 400

    if not customer_name or not country:
        return jsonify({'error': 'customerName and country are required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            INSERT INTO cargo
            (customer_name, country, net_cost, commission, total_paid, requested_date, payment_status, ref_no, contact_person_name, telephone, remarks, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (customer_name, country, net_cost, commission, total_paid, requested_date, payment_status, ref_no, contact_person_name, telephone, remarks, user_id)
        )
        db.commit()
        cargo_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM cargo WHERE id=%s", (cargo_id,))
        row = cursor2.fetchone()
        cursor2.close()
        db.close()
        return jsonify({'success': True, 'cargo': row}), 201
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        return jsonify({'error': 'DB error while saving cargo', 'details': str(e)}), 500

# New: Transport API (Create)
@app.route('/api/transport', methods=['POST'])
@jwt_required()
def create_transport():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    try:
        customer_name = (data.get('customerName') or '').strip()
        agency_ref = (data.get('agencyRef') or '').strip()
        pickup_point = (data.get('pickupPoint') or '').strip()
        dropoff_point = (data.get('dropoffPoint') or '').strip()
        cost = float(data.get('cost') or 0)
        commission = float(data.get('commission') or 0)
        total = float(data.get('total') or (cost + commission))
        date = to_date(data.get('date'))
        telephone = (data.get('telephone') or '').strip()
        vehicle = (data.get('vehicle') or '').strip()
    except Exception as e:
        return jsonify({'error': 'Invalid field types', 'details': str(e)}), 400

    if not customer_name:
        return jsonify({'error': 'customerName is required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            INSERT INTO transport
            (customer_name, agency_ref, pickup_point, dropoff_point, cost, commission, total, date, telephone, vehicle, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (customer_name, agency_ref, pickup_point, dropoff_point, cost, commission, total, date, telephone, vehicle, user_id)
        )
        db.commit()
        t_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM transport WHERE id=%s", (t_id,))
        row = cursor2.fetchone()
        cursor2.close()
        db.close()
        return jsonify({'success': True, 'transport': row}), 201
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        return jsonify({'error': 'DB error while saving transport', 'details': str(e)}), 500

# Reports: list visas
@app.route('/api/visas', methods=['GET'])
@jwt_required()
def list_visas():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM visas ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'visas': rows}), 200
    finally:
        cursor.close(); db.close()

# Reports: list cargo
@app.route('/api/cargo', methods=['GET'])
@jwt_required()
def list_cargo():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM cargo ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'cargo': rows}), 200
    finally:
        cursor.close(); db.close()

# Reports: list transport
@app.route('/api/transport', methods=['GET'])
@jwt_required()
def list_transport():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM transport ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'transport': rows}), 200
    finally:
        cursor.close(); db.close()

# ---------- FINANCIAL API: Expenses ----------
@app.route('/api/expenses', methods=['GET'])
@jwt_required()
def list_expenses():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM expenses ORDER BY expense_date DESC, created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'expenses': rows}), 200
    finally:
        cursor.close(); db.close()

@app.route('/api/expenses', methods=['POST'])
@jwt_required()
def create_expense():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    expense_date = to_date((data.get('date') or None))
    category = (data.get('category') or '').strip() or None
    description = (data.get('description') or '').strip() or None
    try:
        quantity = int(float(data.get('quantity') or 1))
        amount = float(data.get('amount') or 0)
    except Exception:
        return jsonify({'error': 'quantity must be integer and amount must be a number'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            """
            INSERT INTO expenses (expense_date, category, description, quantity, amount, created_by)
            VALUES (%s,%s,%s,%s,%s,%s)
            """,
            (expense_date, category, description, quantity, amount, user_id)
        )
        db.commit()
        new_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM expenses WHERE id=%s", (new_id,))
        row = cursor2.fetchone()
        cursor2.close(); db.close()
        return jsonify({'success': True, 'expense': row}), 201
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while saving expense', 'details': str(e)}), 500

# Update an expense
@app.route('/api/expenses/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_expense(item_id: int):
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    expense_date = to_date((data.get('date') or None))
    category = (data.get('category') or '').strip() or None
    description = (data.get('description') or '').strip() or None
    try:
        quantity = int(float(data.get('quantity') or 1))
        amount = float(data.get('amount') or 0)
    except Exception:
        return jsonify({'error': 'quantity must be integer and amount must be a number'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            UPDATE expenses SET expense_date=%s, category=%s, description=%s, quantity=%s, amount=%s
            WHERE id=%s
            """,
            (expense_date, category, description, quantity, amount, item_id)
        )
        db.commit()
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM expenses WHERE id=%s", (item_id,))
        row = cursor2.fetchone()
        cursor2.close(); db.close()
        if not row:
            return jsonify({'error':'Not found'}), 404
        return jsonify({'success': True, 'expense': row}), 200
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while updating expense', 'details': str(e)}), 500

# Delete an expense
@app.route('/api/expenses/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_expense(item_id: int):
    db = get_db_connection()
    cursor = db.cursor()
    try:
        cursor.execute("DELETE FROM expenses WHERE id=%s", (item_id,))
        db.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while deleting expense', 'details': str(e)}), 500
    finally:
        cursor.close(); db.close()

# ---------- FINANCIAL API: Investments ----------
@app.route('/api/investments', methods=['GET'])
@jwt_required()
def list_investments():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM investments ORDER BY invest_date DESC, created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'investments': rows}), 200
    finally:
        cursor.close(); db.close()

@app.route('/api/investments', methods=['POST'])
@jwt_required()
def create_investment():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    invest_date = to_date((data.get('date') or None))
    name = (data.get('name') or '').strip()
    requested_company = (data.get('requestedCompany') or '').strip() or None
    notes = (data.get('notes') or '').strip() or None
    try:
        required_amount = float(data.get('requiredAmount') or 0)
        amount_paid = float(data.get('amountPaid') or 0)
        # Always compute remaining from required - paid
        amount_remaining = required_amount - amount_paid
        if amount_remaining < 0:
            amount_remaining = 0.0
        required_interest = float(data.get('requiredInterest') or 0)
    except Exception:
        return jsonify({'error': 'requiredAmount, amountPaid, amountRemaining, requiredInterest must be numbers'}), 400
    if not name:
        return jsonify({'error': 'name is required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            """
            INSERT INTO investments (invest_date, name, amount, required_amount, requested_company, amount_paid, amount_remaining, required_interest, notes, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (invest_date, name, 0.00, required_amount, requested_company, amount_paid, amount_remaining, required_interest, notes, user_id)
        )
        db.commit()
        new_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM investments WHERE id=%s", (new_id,))
        row = cursor2.fetchone()
        cursor2.close(); db.close()
        return jsonify({'success': True, 'investment': row}), 201
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while saving investment', 'details': str(e)}), 500

@app.route('/api/investments/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_investment(item_id: int):
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    invest_date = to_date((data.get('date') or None))
    name = (data.get('name') or '').strip()
    requested_company = (data.get('requestedCompany') or '').strip() or None
    notes = (data.get('notes') or '').strip() or None
    try:
        required_amount = float(data.get('requiredAmount') or 0)
        amount_paid = float(data.get('amountPaid') or 0)
        # Always compute remaining from required - paid on updates
        amount_remaining = required_amount - amount_paid
        if amount_remaining < 0:
            amount_remaining = 0.0
        required_interest = float(data.get('requiredInterest') or 0)
    except Exception:
        return jsonify({'error': 'requiredAmount, amountPaid, amountRemaining, requiredInterest must be numbers'}), 400
    if not name:
        return jsonify({'error': 'name is required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            UPDATE investments
            SET invest_date=%s, name=%s, required_amount=%s, requested_company=%s,
                amount_paid=%s, amount_remaining=%s, required_interest=%s, notes=%s
            WHERE id=%s
            """,
            (invest_date, name, required_amount, requested_company,
             amount_paid, amount_remaining, required_interest, notes, item_id)
        )
        db.commit()
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM investments WHERE id=%s", (item_id,))
        row = cursor2.fetchone()
        cursor2.close(); db.close()
        if not row:
            return jsonify({'error':'Not found'}), 404
        return jsonify({'success': True, 'investment': row}), 200
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while updating investment', 'details': str(e)}), 500

@app.route('/api/investments/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_investment(item_id: int):
    db = get_db_connection()
    cursor = db.cursor()
    try:
        cursor.execute("DELETE FROM investments WHERE id=%s", (item_id,))
        db.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while deleting investment', 'details': str(e)}), 500
    finally:
        cursor.close(); db.close()

# ---------- FINANCIAL API: Receivable Loans ----------
@app.route('/api/receivable-loans', methods=['GET'])
@jwt_required()
def list_receivable_loans():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM receivable_loans ORDER BY issued_date DESC, created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'receivableLoans': rows}), 200
    finally:
        cursor.close(); db.close()

@app.route('/api/receivable-loans', methods=['POST'])
@jwt_required()
def create_receivable_loan():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    issued_date = to_date((data.get('issuedDate') or None))
    borrower = (data.get('borrower') or '').strip()
    due_date = to_date((data.get('dueDate') or None))
    status = (data.get('status') or 'Pending').strip() or 'Pending'
    notes = (data.get('notes') or '').strip() or None
    try:
        amount = float(data.get('amount') or 0)
    except Exception:
        return jsonify({'error': 'amount must be a number'}), 400
    if not borrower:
        return jsonify({'error': 'borrower is required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            """
            INSERT INTO receivable_loans (issued_date, borrower, amount, due_date, status, notes, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            """,
            (issued_date, borrower, amount, due_date, status, notes, user_id)
        )
        db.commit()
        new_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM receivable_loans WHERE id=%s", (new_id,))
        row = cursor2.fetchone()
        cursor2.close(); db.close()
        return jsonify({'success': True, 'receivableLoan': row}), 201
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while saving receivable loan', 'details': str(e)}), 500

# ---------- FINANCIAL API: Received Loans ----------
@app.route('/api/received-loans', methods=['GET'])
@jwt_required()
def list_received_loans():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM received_loans ORDER BY received_date DESC, created_at DESC")
        rows = cursor.fetchall()
        return jsonify({'receivedLoans': rows}), 200
    finally:
        cursor.close(); db.close()

@app.route('/api/received-loans', methods=['POST'])
@jwt_required()
def create_received_loan():
    user_id = int(get_jwt_identity())
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'error': 'Invalid JSON', 'details': str(e)}), 400

    def to_date(d):
        if not d:
            return None
        return d[:10]

    received_date = to_date((data.get('receivedDate') or None))
    lender = (data.get('lender') or '').strip()
    due_date = to_date((data.get('dueDate') or None))
    notes = (data.get('notes') or '').strip() or None
    status = (data.get('status') or 'Active').strip() or 'Active'
    try:
        amount = float(data.get('amount') or 0)
        interest_rate = float(data.get('interestRate') or 0)
    except Exception:
        return jsonify({'error': 'amount and interestRate must be numbers'}), 400
    if not lender:
        return jsonify({'error': 'lender is required'}), 400

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            """
            INSERT INTO received_loans (received_date, lender, amount, due_date, interest_rate, status, notes, created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (received_date, lender, amount, due_date, interest_rate, status, notes, user_id)
        )
        db.commit()
        new_id = cursor.lastrowid
        cursor.close()
        cursor2 = db.cursor(dictionary=True)
        cursor2.execute("SELECT * FROM received_loans WHERE id=%s", (new_id,))
        row = cursor2.fetchone()
        cursor2.close(); db.close()
        return jsonify({'success': True, 'receivedLoan': row}), 201
    except Exception as e:
        try: db.rollback()
        except Exception: pass
        return jsonify({'error': 'DB error while saving received loan', 'details': str(e)}), 500

# ---------------- GALLERY LIST ----------------
@app.route('/api/gallery', methods=['GET'])
def list_gallery():
    """Return a list of image URLs available in static/uploads."""
    uploads_dir = os.path.join(app.static_folder, 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    allowed = ('.png', '.jpg', '.jpeg', '.gif', '.webp')
    try:
        files = [
            '/static/uploads/' + f
            for f in sorted(os.listdir(uploads_dir))
            if f.lower().endswith(allowed)
        ]
    except FileNotFoundError:
        files = []
    return jsonify({'images': files})

# ---------------- RUN APP ----------------
if __name__ == '__main__':
    ensure_default_user()  # Make sure default user exists
    ensure_tickets_table()  # Make sure tickets table exists
    ensure_visas_table()
    ensure_cargo_table()
    ensure_transport_table()
    ensure_financial_tables()
    app.run(debug=True)
