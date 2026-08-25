# ============================================================
#   CHUDI WALA - Main Flask Application
#   app.py — Single file backend for the entire store
#
#   HOW TO RUN: Double-click run_chudiwala.bat
#   HOW TO EDIT: Read README.md for easy editing guide
# ============================================================

import os
import re
import json
import sqlite3
import qrcode
from datetime import datetime, date
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, send_from_directory, g
)

# ============================================================
#   APP SETUP
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = 'chudiwala-secret-key-2026'

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'bangles')
STATIC_IMAGES  = os.path.join(BASE_DIR, 'static', 'images')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_IMAGES, exist_ok=True)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}

# ============================================================
#   CONFIG LOADER
# ============================================================

def load_config():
    config_path = os.path.join(BASE_DIR, 'config.json')
    with open(config_path, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    return {k: v for k, v in raw.items() if not k.startswith('_')}

CONFIG = load_config()

# ============================================================
#   UPI QR CODE GENERATOR
# ============================================================

def generate_upi_qr():
    upi_string = (
        f"upi://pay?pa={CONFIG['upi_id']}"
        f"&pn={CONFIG['upi_name'].replace(' ', '%20')}"
        f"&cu=INR"
    )
    qr = qrcode.QRCode(version=1, box_size=8, border=4)
    qr.add_data(upi_string)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#7A1635", back_color="white")
    qr_path = os.path.join(STATIC_IMAGES, 'upi_qr.png')
    img.save(qr_path)
    print(f"  [QR] UPI QR code saved to: {qr_path}")

# ============================================================
#   DATABASE SETUP
# ============================================================

DB_PATH = os.path.join(BASE_DIR, 'chudiwala.db')

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def make_slug(text):
    """Convert text to URL-safe slug e.g. 'Bridal Chooda' → 'bridal-chooda'"""
    slug = text.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[\s_]+', '-', slug)
    return slug

def init_db():
    """Create all tables and seed default data on first run"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # --- Products ---
    cur.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            title          TEXT NOT NULL,
            description    TEXT DEFAULT '',
            price          REAL NOT NULL,
            original_price REAL DEFAULT 0,
            sizes          TEXT DEFAULT '["2.4","2.6","2.8"]',
            colors         TEXT DEFAULT '["Red","Gold"]',
            stock          INTEGER DEFAULT 10,
            images         TEXT DEFAULT '[]',
            category       TEXT DEFAULT 'bangles',
            is_visible     INTEGER DEFAULT 1,
            created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- Customers ---
    cur.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            phone         TEXT UNIQUE NOT NULL,
            email         TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- Orders ---
    cur.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id          INTEGER,
            customer_name        TEXT NOT NULL,
            phone                TEXT NOT NULL,
            email                TEXT DEFAULT '',
            address              TEXT NOT NULL,
            pincode              TEXT NOT NULL,
            landmark             TEXT DEFAULT '',
            items                TEXT NOT NULL,
            total                REAL NOT NULL,
            payment_method       TEXT DEFAULT 'COD',
            upi_txn_id           TEXT DEFAULT '',
            special_instructions TEXT DEFAULT '',
            status               TEXT DEFAULT 'New Order',
            created_at           DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at           DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- Categories (NEW) ---
    cur.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            slug         TEXT UNIQUE NOT NULL,
            description  TEXT DEFAULT '',
            banner_image TEXT DEFAULT '',
            is_visible   INTEGER DEFAULT 1,
            sort_order   INTEGER DEFAULT 0,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- Navigation Items ---
    cur.execute('''
        CREATE TABLE IF NOT EXISTS nav_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            label        TEXT NOT NULL,
            link_type    TEXT DEFAULT 'custom',
            link_value   TEXT DEFAULT '/',
            parent_id    INTEGER DEFAULT NULL,
            sort_order   INTEGER DEFAULT 0,
            is_visible   INTEGER DEFAULT 1,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- Size Inventory (per-size stock tracking) ---
    cur.execute('''
        CREATE TABLE IF NOT EXISTS size_inventory (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            size       TEXT NOT NULL,
            stock      INTEGER DEFAULT 0,
            UNIQUE(product_id, size)
        )
    ''')

    conn.commit()

    # --- Seed Products (first run only) ---
    cur.execute('SELECT COUNT(*) FROM products')
    if cur.fetchone()[0] == 0:
        print("  [DB] Seeding dummy bangle products...")
        dummy_products = [
            {'title': 'Red Bridal Chooda Set', 'description': 'Gorgeous red chooda bangle set, perfect for brides. Traditional design with golden work. Set of 21 bangles in each size.', 'price': 599, 'original_price': 899, 'sizes': json.dumps(['2.4', '2.6', '2.8']), 'colors': json.dumps(['Red', 'Maroon', 'Pink']), 'stock': 15, 'category': 'bridal-chooda', 'images': json.dumps([])},
            {'title': 'Gold Plated Kada', 'description': 'Elegant gold plated brass kada with intricate floral engravings. Suitable for daily wear and festive occasions.', 'price': 349, 'original_price': 499, 'sizes': json.dumps(['2.2', '2.4', '2.6', '2.8', '2.10']), 'colors': json.dumps(['Gold', 'Silver']), 'stock': 25, 'category': 'daily-wear', 'images': json.dumps([])},
            {'title': 'Multicolor Glass Bangles Set', 'description': 'Set of 12 vibrant multicolor glass bangles. Lightweight and comfortable for everyday wear.', 'price': 199, 'original_price': 299, 'sizes': json.dumps(['2.4', '2.6', '2.8']), 'colors': json.dumps(['Multicolor', 'Blue Set', 'Green Set']), 'stock': 50, 'category': 'glass-bangles', 'images': json.dumps([])},
            {'title': 'Silver Oxidized Kada', 'description': 'Handcrafted silver oxidized kada with tribal motifs. Pairs beautifully with ethnic outfits.', 'price': 449, 'original_price': 649, 'sizes': json.dumps(['2.2', '2.4', '2.6', '2.8', '2.10']), 'colors': json.dumps(['Antique Silver']), 'stock': 20, 'category': 'daily-wear', 'images': json.dumps([])},
            {'title': 'Kundan Meenakari Bangle Set', 'description': 'Stunning kundan meenakari work bangles in vibrant colors. Traditional Rajasthani craftsmanship.', 'price': 299, 'original_price': 449, 'sizes': json.dumps(['2.4', '2.6', '2.8']), 'colors': json.dumps(['Blue', 'Green', 'Pink', 'White']), 'stock': 30, 'category': 'kundan-sets', 'images': json.dumps([])},
            {'title': 'Lac Bangle Set (12 pcs)', 'description': 'Traditional lac (lacquer) bangles with mirror work. Made by skilled artisans.', 'price': 249, 'original_price': 399, 'sizes': json.dumps(['2.4', '2.6', '2.8']), 'colors': json.dumps(['Red & Orange', 'Yellow & Green', 'Pink & Purple']), 'stock': 40, 'category': 'traditional-lac', 'images': json.dumps([])},
        ]
        for p in dummy_products:
            cur.execute('INSERT INTO products (title, description, price, original_price, sizes, colors, stock, category, images) VALUES (:title, :description, :price, :original_price, :sizes, :colors, :stock, :category, :images)', p)
        conn.commit()
        print(f"  [DB] Seeded {len(dummy_products)} products.")

    # --- Seed Categories (first run only) ---
    cur.execute('SELECT COUNT(*) FROM categories')
    if cur.fetchone()[0] == 0:
        print("  [DB] Seeding default categories...")
        default_cats = [
            ('Bridal Chooda', 'bridal-chooda', 'Stunning red & gold chooda sets for brides', 0),
            ('Daily Wear',    'daily-wear',    'Elegant bangles for everyday occasions',       1),
            ('Glass Bangles', 'glass-bangles', 'Vibrant & lightweight glass bangle sets',      2),
            ('Kundan Sets',   'kundan-sets',   'Royal kundan & meenakari jewellery',           3),
            ('Silk Thread',   'silk-thread',   'Handcrafted silk thread bangle sets',          4),
            ('Traditional Lac','traditional-lac','Artisan-crafted lac bangles with mirror work',5),
        ]
        for name, slug, desc, order in default_cats:
            cur.execute('INSERT INTO categories (name, slug, description, sort_order) VALUES (?, ?, ?, ?)', (name, slug, desc, order))
        conn.commit()
        print("  [DB] Seeded 6 categories.")

    # --- Seed Nav Items (first run only) ---
    cur.execute('SELECT COUNT(*) FROM nav_items')
    if cur.fetchone()[0] == 0:
        print("  [DB] Seeding default nav items...")
        default_nav = [
            ('Home',        'page',     '/',            None, 0),
            ('Collections', 'custom',   '/#products',   None, 1),
            ('Size Guide',  'page',     '/size-guide',  None, 2),
            ('My Orders',   'page',     '/my-orders',   None, 3),
        ]
        for label, ltype, lval, parent, order in default_nav:
            cur.execute('INSERT INTO nav_items (label, link_type, link_value, parent_id, sort_order) VALUES (?,?,?,?,?)', (label, ltype, lval, parent, order))
        conn.commit()
        print("  [DB] Seeded 4 nav items.")

    conn.close()

# ============================================================
#   HELPERS
# ============================================================

def parse_product(row):
    p = dict(row)
    p['sizes']  = json.loads(p.get('sizes') or '[]')
    p['colors'] = json.loads(p.get('colors') or '[]')
    p['images'] = json.loads(p.get('images') or '[]')
    return p

def parse_order(row):
    """Parse order row — uses 'order_items' key to avoid conflict with dict.items()"""
    o = dict(row)
    o['order_items'] = json.loads(o.get('items') or '[]')
    return o

def parse_nav(row):
    return dict(row)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

ORDER_STATUSES = ['New Order', 'In Packing', 'Rider Assigned', 'Out for Delivery', 'Delivered']

def get_next_status(current_status):
    try:
        idx = ORDER_STATUSES.index(current_status)
        if idx < len(ORDER_STATUSES) - 1:
            return ORDER_STATUSES[idx + 1]
    except ValueError:
        pass
    return current_status

# ============================================================
#   CONTEXT PROCESSOR — injects nav & categories into ALL templates
# ============================================================

@app.context_processor
def inject_global():
    """
    Auto-injects into every template:
      nav_tree         — list of {item, children} dicts for dynamic navbar
      visible_categories — list of visible category dicts
    """
    try:
        db = get_db()
        # Top-level nav items
        top_nav = db.execute(
            'SELECT * FROM nav_items WHERE is_visible=1 AND parent_id IS NULL ORDER BY sort_order'
        ).fetchall()

        nav_tree = []
        for item in top_nav:
            children = db.execute(
                'SELECT * FROM nav_items WHERE parent_id=? AND is_visible=1 ORDER BY sort_order',
                (item['id'],)
            ).fetchall()
            nav_tree.append({
                'item':     dict(item),
                'children': [dict(c) for c in children]
            })

        cats = db.execute(
            'SELECT * FROM categories WHERE is_visible=1 ORDER BY sort_order'
        ).fetchall()
        visible_categories = [dict(c) for c in cats]

    except Exception:
        nav_tree = []
        visible_categories = []

    return dict(nav_tree=nav_tree, visible_categories=visible_categories)

# ============================================================
#   LOGIN DECORATORS
# ============================================================

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'customer_id' not in session:
            flash('Pehle login karein (Please login first)', 'error')
            return redirect(url_for('login_page', next=request.url))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login_page'))
        return f(*args, **kwargs)
    return decorated

# ============================================================
#   STATIC FILE SERVING
# ============================================================

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'uploads'), filename)

# ============================================================
#   CUSTOMER ROUTES — Home, Products, Categories, Size Guide
# ============================================================

@app.route('/')
def index():
    db = get_db()
    products = db.execute('SELECT * FROM products WHERE is_visible=1 ORDER BY created_at DESC').fetchall()
    products = [parse_product(p) for p in products]
    return render_template('index.html', products=products, config=CONFIG)


@app.route('/category/<slug>')
def category_page(slug):
    """Category landing page — shows all products in that category"""
    db = get_db()
    cat_row = db.execute('SELECT * FROM categories WHERE slug=? AND is_visible=1', (slug,)).fetchone()
    if not cat_row:
        flash('Category nahi mili (Category not found)', 'error')
        return redirect(url_for('index'))
    category = dict(cat_row)

    products = db.execute(
        'SELECT * FROM products WHERE category=? AND is_visible=1 ORDER BY created_at DESC',
        (slug,)
    ).fetchall()
    products = [parse_product(p) for p in products]
    return render_template('category.html', category=category, products=products, config=CONFIG)


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    db = get_db()
    row = db.execute('SELECT * FROM products WHERE id=? AND is_visible=1', (product_id,)).fetchone()
    if not row:
        flash('Product nahi mila (Product not found)', 'error')
        return redirect(url_for('index'))
    product = parse_product(row)
    return render_template('product.html', product=product, config=CONFIG)


@app.route('/size-guide')
def size_guide():
    return render_template('size_guide.html', config=CONFIG)

# ============================================================
#   CUSTOMER ROUTES — Cart
# ============================================================

@app.route('/cart')
def cart_page():
    return render_template('cart.html', config=CONFIG)

# ============================================================
#   CUSTOMER ROUTES — Auth
# ============================================================

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if 'customer_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        phone    = request.form.get('phone', '').strip()
        password = request.form.get('password', '').strip()
        if not phone or not password:
            flash('Phone aur password dono bharen', 'error')
            return render_template('login.html', config=CONFIG)
        db = get_db()
        customer = db.execute('SELECT * FROM customers WHERE phone=?', (phone,)).fetchone()
        if customer and check_password_hash(customer['password_hash'], password):
            session['customer_id']   = customer['id']
            session['customer_name'] = customer['name']
            flash(f"Swagat hai, {customer['name']}!", 'success')
            next_url = request.args.get('next')
            return redirect(next_url if next_url else url_for('index'))
        else:
            flash('Phone ya password galat hai', 'error')

    return render_template('login.html', config=CONFIG)


@app.route('/signup', methods=['POST'])
def signup_page():
    name     = request.form.get('name', '').strip()
    phone    = request.form.get('phone', '').strip()
    email    = request.form.get('email', '').strip()
    password = request.form.get('password', '').strip()
    confirm  = request.form.get('confirm_password', '').strip()

    if not name or not phone or not password:
        flash('Naam, phone aur password zaroori hai', 'error')
        return redirect(url_for('login_page'))
    if password != confirm:
        flash('Passwords match nahi karte', 'error')
        return redirect(url_for('login_page'))
    if len(password) < 6:
        flash('Password kam se kam 6 characters ka hona chahiye', 'error')
        return redirect(url_for('login_page'))

    db = get_db()
    if db.execute('SELECT id FROM customers WHERE phone=?', (phone,)).fetchone():
        flash('Ye phone number pehle se registered hai', 'error')
        return redirect(url_for('login_page'))

    hashed = generate_password_hash(password)
    cur = db.execute('INSERT INTO customers (name, phone, email, password_hash) VALUES (?,?,?,?)', (name, phone, email, hashed))
    db.commit()
    session['customer_id']   = cur.lastrowid
    session['customer_name'] = name
    flash(f"Account ban gaya, {name}!", 'success')
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.pop('customer_id', None)
    session.pop('customer_name', None)
    flash('Aap logout ho gaye', 'info')
    return redirect(url_for('index'))

# ============================================================
#   CUSTOMER ROUTES — Checkout & Orders
# ============================================================

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout_page():
    db = get_db()
    customer = db.execute('SELECT * FROM customers WHERE id=?', (session['customer_id'],)).fetchone()
    customer = dict(customer) if customer else {}

    if request.method == 'POST':
        name           = request.form.get('name', '').strip()
        phone          = request.form.get('phone', '').strip()
        email          = request.form.get('email', '').strip()
        address        = request.form.get('address', '').strip()
        pincode        = request.form.get('pincode', '').strip()
        landmark       = request.form.get('landmark', '').strip()
        special_instr  = request.form.get('special_instructions', '').strip()
        payment_method = request.form.get('payment_method', 'COD').strip()
        upi_txn_id     = request.form.get('upi_txn_id', '').strip()
        cart_json      = request.form.get('cart_json', '[]').strip()

        try:
            items = json.loads(cart_json)
        except Exception:
            items = []

        if not items:
            flash('Cart khali hai! Pehle kuch add karein', 'error')
            return redirect(url_for('cart_page'))
        if not name or not phone or not address or not pincode:
            flash('Zaroori details bharen', 'error')
            return render_template('checkout.html', config=CONFIG, customer=customer)

        total = sum(float(item.get('price', 0)) * int(item.get('quantity', 1)) for item in items)
        cur = db.execute('''
            INSERT INTO orders
            (customer_id, customer_name, phone, email, address, pincode, landmark,
             items, total, payment_method, upi_txn_id, special_instructions, status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'New Order')
        ''', (session.get('customer_id'), name, phone, email, address, pincode, landmark,
              json.dumps(items), total, payment_method, upi_txn_id, special_instr))
        db.commit()
        return redirect(url_for('order_confirm', order_id=cur.lastrowid))

    return render_template('checkout.html', config=CONFIG, customer=customer)


@app.route('/order-confirm/<int:order_id>')
@login_required
def order_confirm(order_id):
    db = get_db()
    row = db.execute('SELECT * FROM orders WHERE id=? AND customer_id=?', (order_id, session['customer_id'])).fetchone()
    if not row:
        flash('Order nahi mila', 'error')
        return redirect(url_for('index'))
    return render_template('order_confirm.html', order=parse_order(row), config=CONFIG)


@app.route('/my-orders')
@login_required
def my_orders():
    db = get_db()
    rows = db.execute('SELECT * FROM orders WHERE customer_id=? ORDER BY created_at DESC', (session['customer_id'],)).fetchall()
    orders = [parse_order(r) for r in rows]
    return render_template('my_orders.html', orders=orders, config=CONFIG)

# ============================================================
#   IMAGE UPLOAD API
# ============================================================

@app.route('/api/upload-image', methods=['POST'])
@admin_required
def upload_image():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No file sent'})
    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'})
    if not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'File type not allowed'})
    ext      = file.filename.rsplit('.', 1)[1].lower()
    filename = f"bangle_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
    file.save(os.path.join(UPLOAD_FOLDER, filename))
    return jsonify({'success': True, 'filename': f'bangles/{filename}'})

# ============================================================
#   ADMIN ROUTES — Auth
# ============================================================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login_page():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        if request.form.get('password', '').strip() == CONFIG['admin_password']:
            session['admin_logged_in'] = True
            flash('Admin panel mein swagat!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Galat password (Wrong password)', 'error')
    return render_template('admin/admin_login.html', config=CONFIG)


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login_page'))


@app.route('/admin')
@admin_required
def admin_root():
    return redirect(url_for('admin_dashboard'))

# ============================================================
#   ADMIN ROUTES — Dashboard
# ============================================================

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db()
    today = date.today().strftime('%Y-%m-%d')
    today_stats = db.execute('SELECT COUNT(*) as cnt, COALESCE(SUM(total),0) as rev FROM orders WHERE DATE(created_at)=?', (today,)).fetchone()
    pending     = db.execute("SELECT COUNT(*) FROM orders WHERE status NOT IN ('Delivered')").fetchone()[0]
    recent_orders = [parse_order(r) for r in db.execute('SELECT * FROM orders ORDER BY created_at DESC LIMIT 10').fetchall()]
    return render_template('admin/admin_dashboard.html',
        config=CONFIG, today_orders=today_stats['cnt'],
        today_revenue=today_stats['rev'], pending_orders=pending,
        recent_orders=recent_orders)

# ============================================================
#   ADMIN ROUTES — Orders
# ============================================================

@app.route('/admin/orders')
@admin_required
def admin_orders():
    db = get_db()
    current_status = request.args.get('status', 'All')
    if current_status == 'All':
        rows = db.execute('SELECT * FROM orders ORDER BY created_at DESC').fetchall()
    else:
        rows = db.execute('SELECT * FROM orders WHERE status=? ORDER BY created_at DESC', (current_status,)).fetchall()
    return render_template('admin/admin_orders.html',
        config=CONFIG, orders=[parse_order(r) for r in rows],
        current_status=current_status, statuses=ORDER_STATUSES)


@app.route('/admin/order/<int:order_id>')
@admin_required
def admin_order_detail(order_id):
    db = get_db()
    row = db.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not row:
        flash('Order nahi mila', 'error')
        return redirect(url_for('admin_orders'))
    return render_template('admin/admin_order_detail.html',
        config=CONFIG, order=parse_order(row), statuses=ORDER_STATUSES)


@app.route('/admin/order/<int:order_id>/status', methods=['POST'])
@admin_required
def admin_update_status(order_id):
    db = get_db()
    row = db.execute('SELECT status FROM orders WHERE id=?', (order_id,)).fetchone()
    if not row:
        flash('Order nahi mila', 'error')
        return redirect(url_for('admin_orders'))
    new_status = get_next_status(row['status'])
    db.execute('UPDATE orders SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?', (new_status, order_id))
    db.commit()
    flash(f'Order #{order_id} → {new_status}', 'success')
    return redirect(url_for('admin_order_detail', order_id=order_id))

# ============================================================
#   ADMIN ROUTES — Products
# ============================================================

@app.route('/admin/products')
@admin_required
def admin_products():
    db = get_db()
    products = [parse_product(r) for r in db.execute('SELECT * FROM products ORDER BY created_at DESC').fetchall()]
    return render_template('admin/admin_products.html', config=CONFIG, products=products)


@app.route('/admin/product/<int:product_id>/toggle', methods=['POST'])
@admin_required
def admin_toggle_product(product_id):
    db = get_db()
    row = db.execute('SELECT is_visible FROM products WHERE id=?', (product_id,)).fetchone()
    if row:
        new_val = 0 if row['is_visible'] else 1
        db.execute('UPDATE products SET is_visible=? WHERE id=?', (new_val, product_id))
        db.commit()
        flash(f"Product is now {'visible' if new_val else 'hidden'} on website", 'success')
    return redirect(url_for('admin_products'))


@app.route('/admin/product/<int:product_id>/delete', methods=['POST'])
@admin_required
def admin_delete_product(product_id):
    db = get_db()
    db.execute('DELETE FROM products WHERE id=?', (product_id,))
    db.commit()
    flash('Product delete ho gaya', 'success')
    return redirect(url_for('admin_products'))


@app.route('/admin/product/add', methods=['GET', 'POST'])
@app.route('/admin/product/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def admin_product_edit(product_id=None):
    db = get_db()
    product = None
    if product_id:
        row = db.execute('SELECT * FROM products WHERE id=?', (product_id,)).fetchone()
        if row:
            product = parse_product(row)

    # Categories for dropdown
    categories = [dict(r) for r in db.execute('SELECT * FROM categories WHERE is_visible=1 ORDER BY sort_order').fetchall()]

    if request.method == 'POST':
        title          = request.form.get('title', '').strip()
        description    = request.form.get('description', '').strip()
        price          = float(request.form.get('price', 0) or 0)
        original_price = float(request.form.get('original_price', 0) or 0)
        stock          = int(request.form.get('stock', 0) or 0)
        category       = request.form.get('category', '').strip()
        is_visible     = 1 if request.form.get('is_visible') else 0
        colors_raw     = request.form.get('colors', '').strip()
        images_json    = request.form.get('images_json', '[]').strip()
        sizes          = request.form.getlist('sizes')
        colors         = [c.strip() for c in colors_raw.split(',') if c.strip()]

        if not title or not price:
            flash('Title aur price zaroori hain', 'error')
            return render_template('admin/admin_product_edit.html', config=CONFIG, product=product, categories=categories)

        try:
            images = json.loads(images_json)
        except Exception:
            images = []

        if product_id:
            db.execute('UPDATE products SET title=?,description=?,price=?,original_price=?,sizes=?,colors=?,stock=?,category=?,images=?,is_visible=? WHERE id=?',
                (title, description, price, original_price, json.dumps(sizes), json.dumps(colors), stock, category, json.dumps(images), is_visible, product_id))
            db.commit()
            flash('Product update ho gaya!', 'success')
        else:
            db.execute('INSERT INTO products (title,description,price,original_price,sizes,colors,stock,category,images,is_visible) VALUES (?,?,?,?,?,?,?,?,?,?)',
                (title, description, price, original_price, json.dumps(sizes), json.dumps(colors), stock, category, json.dumps(images), is_visible))
            db.commit()
            flash('Naya product add ho gaya!', 'success')
        return redirect(url_for('admin_products'))

    return render_template('admin/admin_product_edit.html', config=CONFIG, product=product, categories=categories)

# ============================================================
#   ADMIN ROUTES — Category Manager (NEW)
# ============================================================

@app.route('/admin/categories')
@admin_required
def admin_categories():
    """List all categories"""
    db = get_db()
    cats = [dict(r) for r in db.execute('SELECT * FROM categories ORDER BY sort_order').fetchall()]
    # Count products per category
    for cat in cats:
        count = db.execute('SELECT COUNT(*) FROM products WHERE category=?', (cat['slug'],)).fetchone()[0]
        cat['product_count'] = count
    return render_template('admin/admin_categories.html', config=CONFIG, categories=cats)


@app.route('/admin/category/add', methods=['GET', 'POST'])
@app.route('/admin/category/edit/<int:cat_id>', methods=['GET', 'POST'])
@admin_required
def admin_category_edit(cat_id=None):
    """Add or edit a category"""
    db = get_db()
    category = None
    if cat_id:
        row = db.execute('SELECT * FROM categories WHERE id=?', (cat_id,)).fetchone()
        category = dict(row) if row else None

    if request.method == 'POST':
        name         = request.form.get('name', '').strip()
        slug         = request.form.get('slug', '').strip() or make_slug(name)
        description  = request.form.get('description', '').strip()
        banner_image = request.form.get('banner_image', '').strip()
        is_visible   = 1 if request.form.get('is_visible') else 0

        if not name:
            flash('Category naam zaroori hai', 'error')
            return render_template('admin/admin_category_edit.html', config=CONFIG, category=category)

        # Handle banner image upload
        if 'banner_file' in request.files and request.files['banner_file'].filename:
            bfile = request.files['banner_file']
            if allowed_file(bfile.filename):
                ext  = bfile.filename.rsplit('.', 1)[1].lower()
                fname = f"cat_{slug}_{int(datetime.now().timestamp())}.{ext}"
                bfile.save(os.path.join(UPLOAD_FOLDER, fname))
                banner_image = f'bangles/{fname}'

        if cat_id:
            db.execute('UPDATE categories SET name=?,slug=?,description=?,banner_image=?,is_visible=? WHERE id=?',
                (name, slug, description, banner_image, is_visible, cat_id))
            flash('Category update ho gayi!', 'success')
        else:
            max_order = db.execute('SELECT COALESCE(MAX(sort_order),0)+1 FROM categories').fetchone()[0]
            db.execute('INSERT INTO categories (name,slug,description,banner_image,is_visible,sort_order) VALUES (?,?,?,?,?,?)',
                (name, slug, description, banner_image, is_visible, max_order))
            flash('Naya category add ho gaya!', 'success')
        db.commit()
        return redirect(url_for('admin_categories'))

    return render_template('admin/admin_category_edit.html', config=CONFIG, category=category)


@app.route('/admin/category/<int:cat_id>/delete', methods=['POST'])
@admin_required
def admin_delete_category(cat_id):
    db = get_db()
    db.execute('DELETE FROM categories WHERE id=?', (cat_id,))
    db.commit()
    flash('Category delete ho gayi', 'success')
    return redirect(url_for('admin_categories'))


@app.route('/admin/category/<int:cat_id>/toggle', methods=['POST'])
@admin_required
def admin_toggle_category(cat_id):
    db = get_db()
    row = db.execute('SELECT is_visible FROM categories WHERE id=?', (cat_id,)).fetchone()
    if row:
        new_val = 0 if row['is_visible'] else 1
        db.execute('UPDATE categories SET is_visible=? WHERE id=?', (new_val, cat_id))
        db.commit()
        flash(f"Category is now {'visible' if new_val else 'hidden'}", 'success')
    return redirect(url_for('admin_categories'))


@app.route('/admin/category/<int:cat_id>/move', methods=['POST'])
@admin_required
def admin_move_category(cat_id):
    """Move category up or down in sort order"""
    direction = request.form.get('direction', 'up')
    db = get_db()
    current = db.execute('SELECT * FROM categories WHERE id=?', (cat_id,)).fetchone()
    if not current:
        return redirect(url_for('admin_categories'))

    current_order = current['sort_order']
    if direction == 'up':
        # Find the item just above
        swap = db.execute('SELECT * FROM categories WHERE sort_order < ? ORDER BY sort_order DESC LIMIT 1', (current_order,)).fetchone()
    else:
        swap = db.execute('SELECT * FROM categories WHERE sort_order > ? ORDER BY sort_order ASC LIMIT 1', (current_order,)).fetchone()

    if swap:
        db.execute('UPDATE categories SET sort_order=? WHERE id=?', (swap['sort_order'], cat_id))
        db.execute('UPDATE categories SET sort_order=? WHERE id=?', (current_order, swap['id']))
        db.commit()
    return redirect(url_for('admin_categories'))

# ============================================================
#   ADMIN ROUTES — Navigation Manager (NEW)
# ============================================================

@app.route('/admin/navigation')
@admin_required
def admin_navigation():
    """Visual nav tree manager"""
    db = get_db()
    # All top-level items with children
    top_items = [dict(r) for r in db.execute('SELECT * FROM nav_items WHERE parent_id IS NULL ORDER BY sort_order').fetchall()]
    nav_tree_admin = []
    for item in top_items:
        children = [dict(c) for c in db.execute('SELECT * FROM nav_items WHERE parent_id=? ORDER BY sort_order', (item['id'],)).fetchall()]
        nav_tree_admin.append({'item': item, 'children': children})
    return render_template('admin/admin_navigation.html', config=CONFIG, nav_tree=nav_tree_admin)


@app.route('/admin/nav/add', methods=['GET', 'POST'])
@app.route('/admin/nav/edit/<int:nav_id>', methods=['GET', 'POST'])
@admin_required
def admin_nav_edit(nav_id=None):
    """Add or edit a nav item"""
    db = get_db()
    nav_item = None
    if nav_id:
        row = db.execute('SELECT * FROM nav_items WHERE id=?', (nav_id,)).fetchone()
        nav_item = dict(row) if row else None

    # For parent dropdown — only top-level items can be parents
    top_items = [dict(r) for r in db.execute('SELECT * FROM nav_items WHERE parent_id IS NULL ORDER BY sort_order').fetchall()]
    # Categories for the category link type
    categories = [dict(r) for r in db.execute('SELECT * FROM categories ORDER BY sort_order').fetchall()]

    if request.method == 'POST':
        label      = request.form.get('label', '').strip()
        link_type  = request.form.get('link_type', 'custom')
        link_value = request.form.get('link_value', '/').strip()
        parent_id  = request.form.get('parent_id') or None
        is_visible = 1 if request.form.get('is_visible') else 0

        if parent_id:
            try:
                parent_id = int(parent_id)
            except ValueError:
                parent_id = None

        # Build link_value for category type
        if link_type == 'category':
            cat_slug   = request.form.get('cat_slug', '').strip()
            link_value = f'/category/{cat_slug}'

        if not label:
            flash('Label zaroori hai', 'error')
            return render_template('admin/admin_nav_edit.html', config=CONFIG,
                nav_item=nav_item, top_items=top_items, categories=categories)

        if nav_id:
            db.execute('UPDATE nav_items SET label=?,link_type=?,link_value=?,parent_id=?,is_visible=? WHERE id=?',
                (label, link_type, link_value, parent_id, is_visible, nav_id))
            flash('Nav item update ho gaya!', 'success')
        else:
            max_order = db.execute('SELECT COALESCE(MAX(sort_order),0)+1 FROM nav_items WHERE parent_id IS ?', (parent_id,)).fetchone()[0]
            db.execute('INSERT INTO nav_items (label,link_type,link_value,parent_id,sort_order,is_visible) VALUES (?,?,?,?,?,?)',
                (label, link_type, link_value, parent_id, max_order, is_visible))
            flash('Nav item add ho gaya!', 'success')
        db.commit()
        return redirect(url_for('admin_navigation'))

    return render_template('admin/admin_nav_edit.html', config=CONFIG,
        nav_item=nav_item, top_items=top_items, categories=categories)


@app.route('/admin/nav/<int:nav_id>/delete', methods=['POST'])
@admin_required
def admin_delete_nav(nav_id):
    db = get_db()
    # Delete children too
    db.execute('DELETE FROM nav_items WHERE parent_id=?', (nav_id,))
    db.execute('DELETE FROM nav_items WHERE id=?', (nav_id,))
    db.commit()
    flash('Nav item delete ho gaya', 'success')
    return redirect(url_for('admin_navigation'))


@app.route('/admin/nav/<int:nav_id>/toggle', methods=['POST'])
@admin_required
def admin_toggle_nav(nav_id):
    db = get_db()
    row = db.execute('SELECT is_visible FROM nav_items WHERE id=?', (nav_id,)).fetchone()
    if row:
        new_val = 0 if row['is_visible'] else 1
        db.execute('UPDATE nav_items SET is_visible=? WHERE id=?', (new_val, nav_id))
        db.commit()
    return redirect(url_for('admin_navigation'))


@app.route('/admin/nav/<int:nav_id>/move', methods=['POST'])
@admin_required
def admin_move_nav(nav_id):
    direction = request.form.get('direction', 'up')
    db = get_db()
    current = db.execute('SELECT * FROM nav_items WHERE id=?', (nav_id,)).fetchone()
    if not current:
        return redirect(url_for('admin_navigation'))

    current_order = current['sort_order']
    parent_id     = current['parent_id']

    if direction == 'up':
        swap = db.execute('SELECT * FROM nav_items WHERE parent_id IS ? AND sort_order < ? ORDER BY sort_order DESC LIMIT 1',
            (parent_id, current_order)).fetchone()
    else:
        swap = db.execute('SELECT * FROM nav_items WHERE parent_id IS ? AND sort_order > ? ORDER BY sort_order ASC LIMIT 1',
            (parent_id, current_order)).fetchone()

    if swap:
        db.execute('UPDATE nav_items SET sort_order=? WHERE id=?', (swap['sort_order'], nav_id))
        db.execute('UPDATE nav_items SET sort_order=? WHERE id=?', (current_order, swap['id']))
        db.commit()
    return redirect(url_for('admin_navigation'))

# ============================================================
#   ADMIN ROUTES — Kanban Board
# ============================================================

@app.route('/admin/kanban')
@admin_required
def admin_kanban():
    """5-column visual order pipeline board"""
    db = get_db()
    all_orders = [parse_order(dict(r)) for r in
                  db.execute('SELECT * FROM orders ORDER BY created_at DESC').fetchall()]
    columns = {
        'New Order':        [],
        'In Packing':       [],
        'Rider Assigned':   [],
        'Out for Delivery': [],
        'Delivered':        [],
    }
    for o in all_orders:
        status = o.get('status', 'New Order')
        if status in columns:
            columns[status].append(o)
        else:
            columns['New Order'].append(o)
    return render_template('admin/admin_kanban.html', config=CONFIG,
                           columns=columns, ORDER_STATUSES=ORDER_STATUSES)


@app.route('/admin/order/<int:order_id>/quick-status', methods=['POST'])
@admin_required
def admin_quick_status(order_id):
    """Move order to next/previous status from Kanban"""
    direction = request.form.get('direction', 'next')
    db = get_db()
    order = db.execute('SELECT status FROM orders WHERE id=?', (order_id,)).fetchone()
    if order:
        current = order['status']
        idx = ORDER_STATUSES.index(current) if current in ORDER_STATUSES else 0
        if direction == 'next' and idx < len(ORDER_STATUSES) - 1:
            new_status = ORDER_STATUSES[idx + 1]
        elif direction == 'prev' and idx > 0:
            new_status = ORDER_STATUSES[idx - 1]
        else:
            new_status = current
        db.execute('UPDATE orders SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?',
                   (new_status, order_id))
        db.commit()
    return redirect(url_for('admin_kanban'))


# ============================================================
#   ADMIN ROUTES — WhatsApp Trigger Redirect
# ============================================================

@app.route('/admin/order/<int:order_id>/whatsapp/<msg_type>')
@admin_required
def admin_whatsapp_trigger(order_id, msg_type):
    """Redirect to pre-formatted WhatsApp message for customer"""
    import urllib.parse
    db = get_db()
    row = db.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not row:
        flash('Order nahi mila', 'error')
        return redirect(url_for('admin_kanban'))
    order = parse_order(dict(row))
    brand = CONFIG.get('brand_name', 'Chudi Wala')
    phone = order.get('phone', '')
    name  = order.get('customer_name', 'Customer')
    total = int(order.get('total', 0))

    messages = {
        'confirmed': (
            f"Namaste {name} ji!\u00a0\U0001f64f\n\n"
            f"Aapka *{brand}* Order #{order_id} confirm ho gaya hai aur hum packing shuru kar rahe hain!\u00a0\u2705\n"
            f"Order Total: \u20b9{total}\n\n"
            f"Koi bhi query ke liye reply karein. Dhanyavaad!\u00a0\U0001fab6"
        ),
        'dispatched': (
            f"Namaste {name} ji!\u00a0\U0001f69a\n\n"
            f"Aapka *{brand}* Order #{order_id} dispatch ho gaya hai!\n"
            f"Courier ne pick-up kar liya \u2014 jald hi pahunchega.\u00a0\U0001f4e6\n\n"
            f"Koi sawaal ho toh reply karein. Dhanyavaad!\u00a0\U0001fab6"
        ),
        'out_for_delivery': (
            f"Namaste {name} ji!\u00a0\U0001f6f5\n\n"
            f"*Aaj delivery!* Aapka *{brand}* Order #{order_id} aaj deliver hoga!\u00a0\U0001f381\n"
            f"Please ghar pe rahein ya kisi ko receive karne ke liye bata dein.\n\n"
            f"Dhanyavaad aur shopping ke liye shukriya!\u00a0\U0001f49b\U0001fab6"
        ),
    }
    text = messages.get(msg_type, messages['confirmed'])
    target = phone.replace('+', '').replace(' ', '').replace('-', '')
    if len(target) == 10:
        target = '91' + target
    wa_url = f"https://wa.me/{target}?text={urllib.parse.quote(text)}"
    return redirect(wa_url)


# ============================================================
#   ADMIN ROUTES — Print Invoice
# ============================================================

@app.route('/admin/invoice/<int:order_id>/print')
@admin_required
def admin_invoice_print(order_id):
    """Printable / PDF-saveable invoice page"""
    db = get_db()
    row = db.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not row:
        flash('Order nahi mila', 'error')
        return redirect(url_for('admin_orders'))
    order = parse_order(dict(row))
    return render_template('admin/admin_invoice_print.html', config=CONFIG, order=order)


# ============================================================
#   ADMIN ROUTES — Financials Dashboard
# ============================================================

@app.route('/admin/financials')
@admin_required
def admin_financials():
    """Revenue metrics, COD pending, VIP customers"""
    db = get_db()
    all_time  = db.execute("SELECT SUM(total), COUNT(*) FROM orders").fetchone()
    total_revenue = all_time[0] or 0
    total_orders  = all_time[1] or 0

    month_row = db.execute(
        "SELECT SUM(total), COUNT(*) FROM orders WHERE strftime('%Y-%m',created_at)=strftime('%Y-%m','now')"
    ).fetchone()
    month_revenue = month_row[0] or 0
    month_orders  = month_row[1] or 0

    week_row = db.execute(
        "SELECT SUM(total), COUNT(*) FROM orders WHERE created_at >= date('now','-7 days')"
    ).fetchone()
    week_revenue = week_row[0] or 0
    week_orders  = week_row[1] or 0

    cod_pending_row = db.execute(
        "SELECT SUM(total) FROM orders WHERE payment_method='COD' AND status != 'Delivered'"
    ).fetchone()
    cod_pending = cod_pending_row[0] or 0

    cod_count = db.execute("SELECT COUNT(*) FROM orders WHERE payment_method='COD'").fetchone()[0] or 0
    upi_count = db.execute("SELECT COUNT(*) FROM orders WHERE payment_method='UPI'").fetchone()[0] or 0

    top_customers = [dict(r) for r in db.execute('''
        SELECT customer_name, phone, email,
               SUM(total) as total_spent,
               COUNT(*) as order_count
        FROM orders GROUP BY phone
        ORDER BY total_spent DESC LIMIT 10
    ''').fetchall()]

    daily_revenue = [dict(r) for r in db.execute('''
        SELECT date(created_at) as day, SUM(total) as revenue, COUNT(*) as cnt
        FROM orders WHERE created_at >= date('now','-7 days')
        GROUP BY date(created_at) ORDER BY day ASC
    ''').fetchall()]

    return render_template('admin/admin_financials.html', config=CONFIG,
        total_revenue=total_revenue, total_orders=total_orders,
        month_revenue=month_revenue, month_orders=month_orders,
        week_revenue=week_revenue,   week_orders=week_orders,
        cod_pending=cod_pending,
        cod_count=cod_count, upi_count=upi_count,
        top_customers=top_customers,
        daily_revenue=daily_revenue,
    )


# ============================================================
#   ADMIN ROUTES — Size-Matrix Inventory Editor
# ============================================================

BANGLE_SIZES = ['2.2', '2.4', '2.6', '2.8', '2.10']


@app.route('/admin/product/<int:product_id>/size-stock', methods=['GET', 'POST'])
@admin_required
def admin_size_stock(product_id):
    """Per-size inventory matrix editor"""
    db = get_db()
    prod_row = db.execute('SELECT * FROM products WHERE id=?', (product_id,)).fetchone()
    if not prod_row:
        flash('Product nahi mila', 'error')
        return redirect(url_for('admin_products'))
    product = parse_product(dict(prod_row))

    if request.method == 'POST':
        for size in BANGLE_SIZES:
            try:
                qty = max(0, int(request.form.get(f'stock_{size}', 0) or 0))
            except ValueError:
                qty = 0
            db.execute('''
                INSERT INTO size_inventory (product_id, size, stock)
                VALUES (?, ?, ?)
                ON CONFLICT(product_id, size) DO UPDATE SET stock=excluded.stock
            ''', (product_id, size, qty))
        total = db.execute('SELECT SUM(stock) FROM size_inventory WHERE product_id=?', (product_id,)).fetchone()[0] or 0
        db.execute('UPDATE products SET stock=? WHERE id=?', (total, product_id))
        db.commit()
        flash('Size stock update ho gaya!', 'success')
        return redirect(url_for('admin_size_stock', product_id=product_id))

    size_stock = {}
    for r in db.execute('SELECT size, stock FROM size_inventory WHERE product_id=?', (product_id,)).fetchall():
        size_stock[r['size']] = r['stock']

    return render_template('admin/admin_size_stock.html', config=CONFIG,
                           product=product, size_stock=size_stock, BANGLE_SIZES=BANGLE_SIZES)


# ============================================================
#   APP STARTUP
# ============================================================

if __name__ == '__main__':
    print()
    print("=" * 50)
    print("   CHUDI WALA STORE — STARTING UP")
    print("=" * 50)
    print()
    print("  [1/3] Initializing database...")
    init_db()
    print("  [DB] Database ready!")
    print()
    print("  [2/3] Generating UPI QR code...")
    try:
        generate_upi_qr()
    except Exception as e:
        print(f"  [QR] Warning: {e}")
    print()
    print("  [3/3] Starting Flask server...")
    port = CONFIG.get('port', 3000)
    print()
    print(f"  Store URL  : http://localhost:{port}")
    print(f"  Admin URL  : http://localhost:{port}/admin")
    print(f"  Admin Pass : {CONFIG.get('admin_password')}")
    print()
    print("=" * 50)
    print()
    app.run(host='0.0.0.0', port=port, debug=False)
