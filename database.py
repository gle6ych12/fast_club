import sqlite3
from datetime import datetime

DATABASE = "fastclub.db"

def init_db():
    """Инициализирует базу данных"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT NOT NULL,
        price REAL NOT NULL,
        location TEXT NOT NULL,
        image_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        total_price REAL NOT NULL,
        status TEXT DEFAULT 'pending_payment',
        tx_hash TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS order_items (
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER DEFAULT 1,
        price REAL NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(order_id),
        FOREIGN KEY(product_id) REFERENCES products(product_id)
    )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ База данных инициализирована")

def register_user(user_id: int, username: str, password: str) -> bool:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO users (user_id, username, password) VALUES (?, ?, ?)',
                      (user_id, username, password))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username: str, password: str) -> int:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT user_id FROM users WHERE username = ? AND password = ?',
                  (username, password))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

def user_exists(username: str) -> bool:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM users WHERE username = ?', (username,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def add_product(name: str, category: str, description: str, price: float, 
                location: str, image_url: str = None) -> int:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO products (name, category, description, price, location, image_url)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (name, category, description, price, location, image_url))
    conn.commit()
    product_id = cursor.lastrowid
    conn.close()
    return product_id

def get_products_by_category(category: str) -> list:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''SELECT product_id, name, description, price, location, image_url, created_at
                     FROM products WHERE category = ? ORDER BY created_at DESC''', (category,))
    products = cursor.fetchall()
    conn.close()
    return products

def get_product_by_id(product_id: int) -> tuple:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''SELECT product_id, name, description, price, location, image_url, created_at
                     FROM products WHERE product_id = ?''', (product_id,))
    product = cursor.fetchone()
    conn.close()
    return product

def delete_product(product_id: int) -> bool:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM products WHERE product_id = ?', (product_id,))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def get_all_products() -> list:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''SELECT product_id, name, category, description, price, location, image_url, created_at
                     FROM products ORDER BY created_at DESC''')
    products = cursor.fetchall()
    conn.close()
    return products

def create_order(user_id: int, items: list) -> int:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    total_price = 0
    for product_id, quantity in items:
        product = get_product_by_id(product_id)
        if product:
            total_price += product[3] * quantity
    
    cursor.execute('INSERT INTO orders (user_id, total_price, status) VALUES (?, ?, ?)',
                  (user_id, total_price, 'pending_payment'))
    order_id = cursor.lastrowid
    
    for product_id, quantity in items:
        product = get_product_by_id(product_id)
        if product:
            cursor.execute('INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)',
                          (order_id, product_id, quantity, product[3]))
    
    conn.commit()
    conn.close()
    return order_id

def get_order(order_id: int) -> tuple:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT order_id, user_id, total_price, status, tx_hash, created_at FROM orders WHERE order_id = ?',
                  (order_id,))
    order = cursor.fetchone()
    conn.close()
    return order

def get_order_items(order_id: int) -> list:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''SELECT oi.product_id, p.name, oi.quantity, oi.price
                     FROM order_items oi
                     JOIN products p ON oi.product_id = p.product_id
                     WHERE oi.order_id = ?''', (order_id,))
    items = cursor.fetchall()
    conn.close()
    return items

def update_order_status(order_id: int, status: str, tx_hash: str = None) -> bool:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    if tx_hash:
        cursor.execute('UPDATE orders SET status = ?, tx_hash = ? WHERE order_id = ?',
                      (status, tx_hash, order_id))
    else:
        cursor.execute('UPDATE orders SET status = ? WHERE order_id = ?',
                      (status, order_id))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0

def get_pending_orders() -> list:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''SELECT order_id, user_id, total_price, tx_hash, created_at
                     FROM orders WHERE status = 'pending_admin' ORDER BY created_at DESC''')
    orders = cursor.fetchall()
    conn.close()
    return orders

def get_user_orders(user_id: int) -> list:
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT order_id, total_price, status, created_at FROM orders WHERE user_id = ? ORDER BY created_at DESC',
                  (user_id,))
    orders = cursor.fetchall()
    conn.close()
    return orders