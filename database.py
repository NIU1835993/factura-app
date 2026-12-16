import sqlite3
from datetime import datetime
import os

DB_PATH = "data/facturas.db"

def get_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Tabla de clientes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            nif TEXT,
            address TEXT,
            email TEXT,
            created_at TEXT
        )
    """)

    # Tabla de facturas
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            invoice_number TEXT,
            date TEXT,
            notes TEXT,
            created_at TEXT,
            FOREIGN KEY (client_id) REFERENCES clients (id)
        )
    """)

    # Tabla de conceptos de la factura
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER,
            description TEXT,
            quantity REAL,
            unit_price REAL,
            tax_rate REAL DEFAULT 21.0,
            FOREIGN KEY (invoice_id) REFERENCES invoices (id)
        )
    """)

    conn.commit()
    conn.close()

def add_client(name, nif, address, email):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO clients (name, nif, address, email, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (name, nif, address, email, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_all_clients():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clients ORDER BY name")
    clients = cursor.fetchall()
    conn.close()
    return clients

def get_client_by_id(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
    client = cursor.fetchone()
    conn.close()
    return client

def delete_client(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    conn.commit()
    conn.close()
def get_next_invoice_number():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM invoices")
    count = cursor.fetchone()[0]
    conn.close()
    return f"FAC-{count + 1:04d}"

def create_invoice(client_id, invoice_number, date, notes, items):
    """
    items = lista de diccionarios:
    [
        {"description": "...", "quantity": 1, "unit_price": 100, "tax_rate": 21},
        ...
    ]
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO invoices (client_id, invoice_number, date, notes, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (client_id, invoice_number, date, notes, datetime.now().isoformat()))

    invoice_id = cursor.lastrowid

    for item in items:
        cursor.execute("""
            INSERT INTO invoice_items (invoice_id, description, quantity, unit_price, tax_rate)
            VALUES (?, ?, ?, ?, ?)
        """, (
            invoice_id,
            item["description"],
            item["quantity"],
            item["unit_price"],
            item["tax_rate"]
        ))

    conn.commit()
    conn.close()
    return invoice_id

def get_all_invoices():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            invoices.id,
            invoices.invoice_number,
            invoices.date,
            invoices.notes,
            clients.name as client_name
        FROM invoices
        JOIN clients ON invoices.client_id = clients.id
        ORDER BY invoices.id DESC
    """)
    invoices = cursor.fetchall()
    conn.close()
    return invoices
def save_company_info(name, nif, address, email, phone):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS company (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT,
            nif TEXT,
            address TEXT,
            email TEXT,
            phone TEXT
        )
    """)

    cursor.execute("SELECT id FROM company WHERE id = 1")
    exists = cursor.fetchone()

    if exists:
        cursor.execute("""
            UPDATE company SET name=?, nif=?, address=?, email=?, phone=?
            WHERE id = 1
        """, (name, nif, address, email, phone))
    else:
        cursor.execute("""
            INSERT INTO company (id, name, nif, address, email, phone)
            VALUES (1, ?, ?, ?, ?, ?)
        """, (name, nif, address, email, phone))

    conn.commit()
    conn.close()

def get_company_info():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS company (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT,
            nif TEXT,
            address TEXT,
            email TEXT,
            phone TEXT
        )
    """)

    cursor.execute("SELECT * FROM company WHERE id = 1")
    company = cursor.fetchone()
    conn.close()
    return company
