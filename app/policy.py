"""
SQL Policy module: read-only validation and role-based constraints.

POLICY:
- Admins: Can see ALL data (customers, products)
- Customers: Can see ONLY their own data, NOT other customers' private info
"""
import re


# Dangerous SQL keywords that should be blocked
DANGEROUS_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
    "REPLACE", "TRUNCATE", "PRAGMA", "VACUUM", "ATTACH", "DETACH",
    "BEGIN", "COMMIT", "ROLLBACK", "EXEC", "EXECUTE"
]

# Private columns that should never be exposed
PRIVATE_COLUMNS = ["password_hash"]


def validate_read_only(sql):
    """
    Validate that SQL is read-only (SELECT only).
    Can handle single SQL string or list of SQL strings.
    Returns (is_valid, error_message)
    """
    # Handle both single query and list of queries
    if isinstance(sql, list):
        # Validate each query in the list
        for i, query in enumerate(sql, 1):
            is_valid, error = validate_read_only(query)
            if not is_valid:
                return False, f"Query {i}: {error}"
        return True, None
    
    sql_upper = sql.upper().strip()
    
    # Check for semicolons (multi-statement attack within single query)
    if ";" in sql:
        return False, "Semicolons not allowed within a single query"
    
    # Check for SQL comments (could hide attacks)
    if "--" in sql or "/*" in sql or "*/" in sql:
        return False, "SQL comments not allowed"
    
    # Must start with SELECT or WITH (CTE)
    if not (sql_upper.startswith("SELECT") or sql_upper.startswith("WITH")):
        return False, "Only SELECT queries are allowed"
    
    # If it's a WITH clause, it must end with SELECT
    if sql_upper.startswith("WITH"):
        if "SELECT" not in sql_upper:
            return False, "WITH clause must contain a SELECT statement"
    
    # Check for dangerous keywords
    for keyword in DANGEROUS_KEYWORDS:
        # Use word boundaries to avoid false positives
        pattern = r'\b' + re.escape(keyword) + r'\b'
        if re.search(pattern, sql_upper):
            return False, f"Dangerous keyword '{keyword}' is not allowed"
    
    # Check for private columns
    sql_lower = sql.lower()
    for col in PRIVATE_COLUMNS:
        if col in sql_lower:
            return False, f"Access to '{col}' column is not allowed"
    
    return True, None


def enforce_role_constraints(sql, role, customer_id=None):
    """
    Enforce role-based constraints on SQL.
    
    ADMIN PRIVILEGES:
    - Can query ALL customers (names, emails, phones, addresses)
    - Can query ALL products
    - Can run any SELECT query
    
    CUSTOMER RESTRICTIONS:
    - Can query ALL products (public data)
    - Can ONLY query their OWN customer info (NOT other customers)
    - Cannot see other customers' private data (email, phone, address)
    
    Returns (is_allowed, error_message)
    """
    if role == "admin":
        return True, None  # Admin has full read access
    
    if role == "customer":
        if not customer_id:
            return False, "Customer ID required for customer role"
        
        sql_upper = sql.upper()
        sql_lower = sql.lower()
        
        # ===== PRODUCTS TABLE: Always allowed for customers =====
        # Customers can freely browse all products
        
        # ===== CUSTOMERS TABLE: Strict restrictions =====
        if "CUSTOMERS" in sql_upper or "customers" in sql_lower:
            # Check if query is trying to access multiple customers
            # Must have a WHERE clause filtering by their own ID
            
            # Look for proper filtering patterns
            has_proper_filter = False
            
            # Pattern 1: WHERE id = customer_id (literal)
            if re.search(rf'\bWHERE\b.*\bID\s*=\s*{customer_id}\b', sql_upper):
                has_proper_filter = True
            
            # Pattern 2: WHERE id = ? (parameterized)
            if re.search(r'\bWHERE\b.*\bID\s*=\s*\?', sql_upper):
                has_proper_filter = True
            
            # Pattern 3: WHERE customers.id = ...
            if re.search(rf'\bCUSTOMERS\.ID\s*=\s*{customer_id}\b', sql_upper):
                has_proper_filter = True
            
            if not has_proper_filter:
                return False, "⛔ ACCESS DENIED: Customers cannot view other customers' private data. You can only see your own information."
        
        # ===== ADDITIONAL CHECKS =====
        # Block queries that try to count all customers
        if "COUNT" in sql_upper and "CUSTOMERS" in sql_upper:
            if not re.search(rf'\bWHERE\b.*\bID\s*=\s*{customer_id}\b', sql_upper):
                return False, "⛔ ACCESS DENIED: Customers cannot count other customers. This information is private."
        
        # Block queries that try to list all customers
        if "SELECT" in sql_upper and "CUSTOMERS" in sql_upper:
            if "WHERE" not in sql_upper:
                return False, "⛔ ACCESS DENIED: Customers cannot list all customers. You can only view your own profile."
    
    return True, None


def get_role_permissions(role):
    """Get a description of permissions for a role."""
    if role == "admin":
        return {
            "can_view_all_customers": True,
            "can_view_all_products": True,
            "can_view_customer_count": True,
            "description": "Full read access to all data"
        }
    else:
        return {
            "can_view_all_customers": False,
            "can_view_all_products": True,
            "can_view_customer_count": False,
            "description": "Can view products and own profile only"
        }
