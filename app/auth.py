"""
Authentication module: customer login and role management.
"""
import hashlib
from app.db import get_connection


def verify_password(password, password_hash):
    """Verify a password against a stored hash."""
    if ":" not in password_hash:
        return False
    hash_part, salt = password_hash.rsplit(":", 1)
    computed_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return computed_hash == hash_part


def get_all_customers():
    """Get list of all customers for selection."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, city, job FROM customers ORDER BY name")
    customers = cursor.fetchall()
    conn.close()
    return customers


def authenticate_customer(customer_id, password):
    """Authenticate a customer by ID and password."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, email, password_hash FROM customers WHERE id = ?",
        (customer_id,)
    )
    customer = cursor.fetchone()
    conn.close()
    
    if customer and verify_password(password, customer["password_hash"]):
        return {
            "id": customer["id"],
            "name": customer["name"],
            "email": customer["email"]
        }
    return None


def get_customer_by_id(customer_id):
    """Get customer info by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, email FROM customers WHERE id = ?",
        (customer_id,)
    )
    customer = cursor.fetchone()
    conn.close()
    
    if customer:
        return {
            "id": customer["id"],
            "name": customer["name"],
            "email": customer["email"]
        }
    return None


