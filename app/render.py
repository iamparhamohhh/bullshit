"""
Rendering module: table formatting and money display.
"""


def cents_to_dollars(cents):
    """Convert cents to dollar string."""
    if cents is None:
        return "$0.00"
    return f"${cents / 100:.2f}"


def format_value(value, column_name):
    """Format a value based on its column name."""
    if value is None:
        return "N/A"
    
    # Format currency columns - be specific to avoid formatting count columns
    col_lower = column_name.lower()
    if ("_cents" in col_lower or 
        ("price" in col_lower and "count" not in col_lower) or 
        ("revenue" in col_lower) or 
        ("total" in col_lower and ("cents" in col_lower or "price" in col_lower or "revenue" in col_lower or "spent" in col_lower))):
        if isinstance(value, (int, float)):
            return cents_to_dollars(value)
    
    return str(value)


# print_table removed - only used by CLI, web UI uses format_value directly

