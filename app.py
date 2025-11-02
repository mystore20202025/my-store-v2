from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from config import Config
from utils import save_image, allowed_file

app = Flask(__name__)
app.config.from_object(Config)

# إنشاء مجلدات التخزين
os.makedirs('database', exist_ok=True)
os.makedirs('static/images/uploads', exist_ok=True)

def get_db_connection():
    """الاتصال بقاعدة البيانات"""
    conn = sqlite3.connect('database/store.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """تهيئة قاعدة البيانات"""
    conn = get_db_connection()
    
    # جدول المنتجات
    conn.execute('''CREATE TABLE IF NOT EXISTS products
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  price REAL NOT NULL,
                  description TEXT,
                  image TEXT,
                  category TEXT,
                  available BOOLEAN DEFAULT 1,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # جدول المستخدمين
    conn.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # جدول الاستفسارات
    conn.execute('''CREATE TABLE IF NOT EXISTS inquiries
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  phone TEXT,
                  email TEXT,
                  message TEXT NOT NULL,
                  product_id INTEGER,
                  product_name TEXT,
                  status TEXT DEFAULT 'unread',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # جدول الإعدادات
    conn.execute('''CREATE TABLE IF NOT EXISTS settings
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  key TEXT UNIQUE NOT NULL,
                  value TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # إضافة مستخدم افتراضي
    try:
        conn.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                    ('admin', 'admin123'))
    except:
        pass
    
    # الإعدادات الافتراضية
    default_settings = [
        ('store_name', 'منصة العرض'),
        ('contact_phone', '+966 123 456 789'),
        ('contact_email', 'info@example.com'),
        ('store_address', 'المملكة العربية السعودية'),
        ('working_hours', 'الأحد - الخميس: 9 ص - 6 م'),
        ('shipping_info', 'توصيل سريع خلال 2-5 أيام'),
        ('free_shipping_limit', '200'),
        ('facebook_url', '#'),
        ('twitter_url', '#'),
        ('instagram_url', '#'),
        ('whatsapp_number', '#')
    ]
    
    for key, value in default_settings:
        try:
            conn.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
        except:
            pass
    
    conn.commit()
    conn.close()

def get_settings():
    """الحصول على جميع الإعدادات"""
    conn = get_db_connection()
    settings = conn.execute('SELECT key, value FROM settings').fetchall()
    conn.close()
    return {setting['key']: setting['value'] for setting in settings}

# حقن الإعدادات في جميع القوالب
@app.context_processor
def inject_settings():
    return dict(settings=get_settings())

# ========== الواجهة الأمامية ==========

@app.route('/')
def index():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products WHERE available = 1 ORDER BY created_at DESC LIMIT 8').fetchall()
    conn.close()
    return render_template('index.html', products=products)

@app.route('/products')
def products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products WHERE available = 1').fetchall()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if product:
        return render_template('product.html', product=product)
    else:
        flash('المنتج غير موجود!', 'danger')
        return redirect(url_for('products'))

@app.route('/inquiry/<int:product_id>', methods=['GET', 'POST'])
def inquiry(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    
    if not product:
        flash('المنتج غير موجود!', 'danger')
        return redirect(url_for('products'))
    
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form.get('email', '')
        message = request.form['message']
        
        conn.execute('''INSERT INTO inquiries (name, phone, email, message, product_id, product_name)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                     (name, phone, email, message, product_id, product['name']))
        conn.commit()
        conn.close()
        
        flash('تم إرسال استفسارك بنجاح! سنتواصل معك قريباً.', 'success')
        return redirect(url_for('product_detail', product_id=product_id))
    
    conn.close()
    return render_template('inquiry.html', product=product)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form.get('email', '')
        message = request.form['message']
        
        conn = get_db_connection()
        conn.execute('INSERT INTO inquiries (name, phone, email, message) VALUES (?, ?, ?, ?)',
                    (name, phone, email, message))
        conn.commit()
        conn.close()
        
        flash('تم إرسال رسالتك بنجاح! سنتواصل معك قريباً.', 'success')
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

# ========== لوحة التحكم ==========

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                           (username, password)).fetchone()
        conn.close()
        
        if user:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('تم تسجيل الدخول بنجاح!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('اسم المستخدم أو كلمة المرور غير صحيحة!', 'danger')
    
    return render_template('auth/login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    
    total_products = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    total_inquiries = conn.execute('SELECT COUNT(*) FROM inquiries').fetchone()[0]
    new_inquiries = conn.execute('SELECT COUNT(*) FROM inquiries WHERE status = "unread"').fetchone()[0]
    
    # عدد الأقسام الفريدة
    categories = conn.execute('SELECT COUNT(DISTINCT category) FROM products WHERE category IS NOT NULL').fetchone()[0]
    
    recent_products = conn.execute('SELECT * FROM products ORDER BY created_at DESC LIMIT 5').fetchall()
    
    conn.close()
    
    return render_template('admin/dashboard.html', 
                         total_products=total_products,
                         total_inquiries=total_inquiries,
                         new_inquiries=new_inquiries,
                         total_categories=categories,
                         recent_products=recent_products)

@app.route('/admin/products')
def admin_products():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products ORDER BY created_at DESC').fetchall()
    conn.close()
    
    return render_template('admin/products.html', products=products)

@app.route('/admin/add-product', methods=['GET', 'POST'])
def add_product():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        description = request.form['description']
        category = request.form['category']
        available = 1 if 'available' in request.form else 0
        
        image_filename = None
        if 'image' in request.files:
            image_file = request.files['image']
            if image_file and allowed_file(image_file.filename):
                image_filename = save_image(image_file)
        
        conn = get_db_connection()
        conn.execute('''INSERT INTO products (name, price, description, image, category, available)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                     (name, price, description, image_filename, category, available))
        conn.commit()
        conn.close()
        
        flash('تم إضافة المنتج بنجاح!', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('admin/add_product.html')

@app.route('/admin/edit-product/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        description = request.form['description']
        category = request.form['category']
        available = 1 if 'available' in request.form else 0
        
        if 'image' in request.files:
            image_file = request.files['image']
            if image_file and allowed_file(image_file.filename):
                image_filename = save_image(image_file)
                conn.execute('''UPDATE products SET name=?, price=?, description=?, 
                             image=?, category=?, available=? WHERE id=?''',
                             (name, price, description, image_filename, category, available, product_id))
            else:
                conn.execute('''UPDATE products SET name=?, price=?, description=?, 
                             category=?, available=? WHERE id=?''',
                             (name, price, description, category, available, product_id))
        else:
            conn.execute('''UPDATE products SET name=?, price=?, description=?, 
                         category=?, available=? WHERE id=?''',
                         (name, price, description, category, available, product_id))
        
        conn.commit()
        conn.close()
        flash('تم تحديث المنتج بنجاح!', 'success')
        return redirect(url_for('admin_products'))
    
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if product:
        return render_template('admin/edit_product.html', product=product)
    else:
        flash('المنتج غير موجود!', 'danger')
        return redirect(url_for('admin_products'))

@app.route('/admin/delete-product/<int:product_id>')
def delete_product(product_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()
    
    flash('تم حذف المنتج بنجاح!', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/inquiries')
def admin_inquiries():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    inquiries = conn.execute('SELECT * FROM inquiries ORDER BY created_at DESC').fetchall()
    conn.close()
    
    return render_template('admin/inquiries.html', inquiries=inquiries)

@app.route('/admin/delete-inquiry/<int:inquiry_id>')
def delete_inquiry(inquiry_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM inquiries WHERE id = ?', (inquiry_id,))
    conn.commit()
    conn.close()
    
    flash('تم حذف الاستفسار بنجاح!', 'success')
    return redirect(url_for('admin_inquiries'))

@app.route('/admin/settings', methods=['GET', 'POST'])
def admin_settings():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    conn = get_db_connection()
    
    if request.method == 'POST':
        # تغيير كلمة المرور
        if 'change_password' in request.form:
            current_password = request.form['current_password']
            new_password = request.form['new_password']
            confirm_password = request.form['confirm_password']
            
            user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                               (session['admin_username'], current_password)).fetchone()
            
            if user:
                if new_password == confirm_password:
                    if len(new_password) >= 6:
                        conn.execute('UPDATE users SET password = ? WHERE username = ?',
                                   (new_password, session['admin_username']))
                        conn.commit()
                        flash('تم تغيير كلمة المرور بنجاح!', 'success')
                    else:
                        flash('كلمة المرور يجب أن تكون 6 أحرف على الأقل!', 'danger')
                else:
                    flash('كلمات المرور غير متطابقة!', 'danger')
            else:
                flash('كلمة المرور الحالية غير صحيحة!', 'danger')
        
        # تحديث إعدادات المتجر
        elif 'update_settings' in request.form:
            settings_to_update = [
                'store_name', 'contact_phone', 'contact_email', 'store_address',
                'working_hours', 'shipping_info', 'free_shipping_limit',
                'facebook_url', 'twitter_url', 'instagram_url', 'whatsapp_number'
            ]
            
            for key in settings_to_update:
                if key in request.form:
                    conn.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
                               (key, request.form[key]))
            
            conn.commit()
            flash('تم حفظ الإعدادات بنجاح!', 'success')
    
    # إحصائيات
    total_products = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    total_inquiries = conn.execute('SELECT COUNT(*) FROM inquiries').fetchone()[0]
    conn.close()
    
    return render_template('admin/settings.html', 
                         total_products=total_products,
                         total_inquiries=total_inquiries)

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('تم تسجيل الخروج بنجاح!', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    print("🚀 تم تشغيل الموقع بنجاح!")
    print("📧 بيانات الدخول: admin / admin123")
    print("🌐 افتح المتصفح واذهب إلى: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
