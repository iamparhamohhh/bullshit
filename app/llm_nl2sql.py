"""
LLM-based Natural Language to SQL conversion using Hugging Face Inference API.
Primary and only method - no rule-based fallback.
Handles typos, complex queries, and all question types.
Uses online LLM only - no local models.
"""
import json
import re
import os
from app.db import get_connection

# Import configuration
try:
    from config import USE_ONLINE_API, HF_MODEL_NAME, HF_TOKEN
except ImportError:
    # Fallback to environment variables if config.py doesn't exist
    USE_ONLINE_API = True  # Always use online API
    HF_MODEL_NAME = os.getenv("HF_MODEL_NAME", "meta-llama/Llama-3.1-70B-Instruct")
    HF_TOKEN = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")

# Import Hugging Face Inference API (online mode only)
try:
    from huggingface_hub import InferenceClient
    INFERENCE_API_AVAILABLE = True
except ImportError:
    INFERENCE_API_AVAILABLE = False
    raise ImportError(
        "Hugging Face Inference API required! Install with: pip install huggingface_hub"
    )


# Model configuration - SMARTEST models for SQL generation (online only)
# Available models:
#   - "meta-llama/Llama-3.1-70B-Instruct" - BEST: Meta's smartest open model
#   - "Qwen/Qwen2.5-72B-Instruct" - Excellent for code/SQL
#   - "mistralai/Mixtral-8x7B-Instruct-v0.1" - Great mixture of experts
#   - "meta-llama/Llama-3.1-8B-Instruct" - Good balance of speed/quality
#   - "google/gemma-2-27b-it" - Google's larger model
try:
    MODEL_NAME = HF_MODEL_NAME
except NameError:
    MODEL_NAME = os.getenv("HF_MODEL_NAME", "meta-llama/Llama-3.1-70B-Instruct")

_inference_client = None

# Conversation memory - stores ONLY the last question for context
_last_question = None
_last_sql = None


# Common typo corrections - expanded list
TYPO_CORRECTIONS = {
    # Products
    "prducts": "products",
    "prodcuts": "products",
    "prodcut": "product",
    "produts": "products",
    "produt": "product",
    "prodcuts": "products",
    # Customers
    "custmers": "customers",
    "custmer": "customer",
    "customrs": "customers",
    "customr": "customer",
    # Orders
    "ordrs": "orders",
    "ordr": "order",
    # Categories
    "categries": "categories",
    "categry": "category",
    "catagories": "categories",
    "catagory": "category",
    "categores": "categories",
    # Price/Amount related
    "pric": "price",
    "prices": "price",
    "dolar": "dollar",
    "dollars": "dollar",
    "dollr": "dollar",
    "dollrs": "dollars",
    "amout": "amount",
    "amoun": "amount",
    "amont": "amount",
    # Other common words
    "revenue": "revenue",  # Keep correct
    "revenu": "revenue",
    "revenew": "revenue",
    "spendng": "spending",
    "spendig": "spending",
    "purchses": "purchases",
    "purchse": "purchase",
    "transactons": "transactions",
    "transacton": "transaction",
    "undr": "under",
    "undre": "under",
    "betwen": "between",
    "betweeen": "between",
    "betwen": "between",
    "abov": "above",
    "belo": "below",
    "les": "less",
    "mor": "more",
    "gretr": "greater",
    "gretar": "greater",
}


def correct_typos(text):
    """Correct common typos in the question."""
    text_lower = text.lower()
    corrected = text
    
    # Apply typo corrections
    for typo, correct in TYPO_CORRECTIONS.items():
        # Use word boundaries to avoid partial matches
        pattern = r'\b' + re.escape(typo) + r'\b'
        corrected = re.sub(pattern, correct, corrected, flags=re.IGNORECASE)
    
    return corrected


def extract_numbers_from_text(text):
    """Extract all numbers from text, including prices."""
    # Find all numbers (including those with $, commas)
    numbers = []
    used_positions = set()  # Track positions of numbers we've already extracted
    
    # Pattern for prices like $30, $30.50, 30 dollars
    price_patterns = [
        (r'\$(\d+(?:\.\d+)?)', r'\$\d+(?:\.\d+)?'),  # Pattern and full match pattern
        (r'(\d+(?:\.\d+)?)\s*dollars?', r'\d+(?:\.\d+)?\s*dollars?'),
        (r'(\d+(?:\.\d+)?)\s*bucks?', r'\d+(?:\.\d+)?\s*bucks?'),
    ]
    
    for pattern, full_pattern in price_patterns:
        for match_obj in re.finditer(pattern, text, re.IGNORECASE):
            try:
                num = float(match_obj.group(1))
                # Convert dollars to cents for database comparison (price_cents stores cents)
                # Store as integer cents to match database format
                cents = int(num * 100)
                start, end = match_obj.span()
                numbers.append((cents, 'price'))
                # Mark this position as used
                for pos in range(start, end):
                    used_positions.add(pos)
            except:
                pass
    
    # Find standalone numbers (but skip those already extracted as prices)
    for match_obj in re.finditer(r'\b(\d+)\b', text):
        start, end = match_obj.span()
        # Skip if this number was already extracted as part of a price
        if any(pos in used_positions for pos in range(start, end)):
            continue
        try:
            num = int(match_obj.group(1))
            if num > 0 and num < 10000:  # Reasonable range
                numbers.append((num, 'number'))
        except:
            pass
    
    return numbers


def get_schema_info():
    """Get database schema information for the prompt."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # DATABASE SCHEMA: customers and products tables
    schema = {
        "tables": {
            "customers": {
                "columns": [
                    "id (INTEGER PRIMARY KEY)",
                    "name (TEXT) - customer full name",
                    "email (TEXT UNIQUE) - PRIVATE: only admin can see all emails",
                    "phone (TEXT) - PRIVATE: only admin can see all phones",
                    "city (TEXT) - city where customer lives",
                    "job (TEXT) - customer's occupation/profession",
                    "age (INTEGER) - customer's age in years",
                    "gender (TEXT) - 'Male' or 'Female'",
                    "password_hash (TEXT) - NEVER expose this"
                ],
                "description": "Customer accounts - PRIVATE data, customers can only see their OWN info"
            },
            "products": {
                "columns": [
                    "id (INTEGER PRIMARY KEY)",
                    "name (TEXT) - product name",
                    "category (TEXT) - product category like 'Electronics', 'Clothing', etc.",
                    "price_cents (INTEGER) - price in cents (e.g., 249900 = $2,499.00)",
                    "stock_qty (INTEGER) - quantity in stock",
                    "description (TEXT) - product description"
                ],
                "description": "Product catalog - PUBLIC data, everyone can see all products"
            }
        }
    }
    
    # Get sample categories from products
    cursor.execute("SELECT DISTINCT category FROM products LIMIT 6")
    categories = [row["category"] for row in cursor.fetchall()]
    schema["sample_categories"] = categories
    
    # Get sample data for better understanding
    cursor.execute("SELECT COUNT(*) as count FROM customers")
    schema["customer_count"] = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM products")
    schema["product_count"] = cursor.fetchone()["count"]
    
    conn.close()
    return schema


def format_schema_prompt(schema):
    """Format schema information for the prompt."""
    prompt = "Database Schema:\n"
    for table_name, table_info in schema["tables"].items():
        prompt += f"\n{table_name} ({table_info['description']}):\n"
        for col in table_info["columns"]:
            prompt += f"  - {col}\n"
    
    if "sample_categories" in schema:
        prompt += f"\nSample categories: {', '.join(schema['sample_categories'])}\n"
    
    prompt += f"\nDatabase contains {schema.get('customer_count', 0)} customers and {schema.get('product_count', 0)} products.\n"
    
    return prompt


def load_model():
    """Initialize online API client (online mode only)."""
    global _inference_client
    
    if _inference_client is None:
        if not INFERENCE_API_AVAILABLE:
            raise RuntimeError("Hugging Face Inference API not available. Install: pip install huggingface_hub")
        
        print("🌐 Using Hugging Face Inference API (online mode - no download needed)")
        print("Note: Requires internet connection and Hugging Face token.")
        print()
        
        # Get token from config, environment, or cache
        try:
            token = HF_TOKEN
        except NameError:
            token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")
        if not token:
            # Try to read from cache
            token_file = os.path.expanduser("~/.cache/huggingface/token")
            if os.path.exists(token_file):
                with open(token_file, 'r') as f:
                    token = f.read().strip()
        
        if not token:
            print("⚠️  No Hugging Face token found.")
            print()
            print("📝 To get started:")
            print("   1. Get your token: https://huggingface.co/settings/tokens")
            print("   2. Run: huggingface-cli login")
            print("   3. Paste your token when prompted")
            print()
            print("   Or set environment variable:")
            print("   export HF_TOKEN=your_token_here  # Linux/Mac")
            print("   set HF_TOKEN=your_token_here     # Windows CMD")
            print()
            print("⏳ Continuing without token (may have rate limits)...")
            print()
        
        _inference_client = InferenceClient(token=token)
        if token:
            print(f"✓ Online API client initialized! Using model: {MODEL_NAME}")
        else:
            print(f"✓ Online API client initialized (no token - rate limited). Using model: {MODEL_NAME}")
    
    return True


def extract_sql_from_response(response):
    """Extract SQL queries from LLM response - handles multiple queries.
    Returns a list of SQL queries (can be single or multiple).
    """
    queries = []
    
    # Look for SQL code blocks first
    sql_blocks = re.findall(r'```sql\s*(.*?)\s*```', response, re.DOTALL | re.IGNORECASE)
    if sql_blocks:
        for block in sql_blocks:
            # Split block by semicolons or new SELECT statements
            block_queries = split_into_queries(block)
            queries.extend(block_queries)
    
    # If no code blocks, look for SELECT statements directly
    if not queries:
        # Remove markdown formatting if present
        cleaned = re.sub(r'^```\w*\n?', '', response, flags=re.IGNORECASE)
        cleaned = re.sub(r'\n?```$', '', cleaned, flags=re.IGNORECASE)
        queries = split_into_queries(cleaned)
    
    # Clean up queries
    cleaned_queries = []
    for sql in queries:
        sql = sql.strip()
        # Remove trailing semicolons
        sql = sql.rstrip(';')
        sql = sql.strip()
        if sql and sql.upper().startswith('SELECT'):
            cleaned_queries.append(sql)
    
    return cleaned_queries if cleaned_queries else None


def split_into_queries(text):
    """Split text into individual SQL queries.
    Handles queries separated by newlines, semicolons, or numbered lists.
    """
    queries = []
    
    # Split by semicolons first (if any)
    parts = re.split(r';\s*\n?', text)
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        # Check if this part contains multiple SELECT statements
        # Look for patterns like "Query 1:", "1.", or just multiple SELECTs
        select_pattern = r'(SELECT.*?)(?=\s*(?:SELECT|$))'
        matches = re.findall(select_pattern, part, re.DOTALL | re.IGNORECASE)
        
        if matches:
            queries.extend(matches)
        elif part.upper().startswith('SELECT'):
            queries.append(part)
    
    # If no semicolons, try splitting by numbered patterns or double newlines
    if len(queries) == 0:
        # Try splitting by patterns like "Query 1:", "1.", or double newlines
        parts = re.split(r'(?:\n\s*\n|\d+\.\s*|Query\s+\d+:\s*)', text, flags=re.IGNORECASE)
        for part in parts:
            part = part.strip()
            if part and part.upper().startswith('SELECT'):
                queries.append(part)
    
    # If still no queries found, try to find all SELECT statements
    if len(queries) == 0:
        select_matches = re.findall(r'(SELECT[^;]+)', text, re.DOTALL | re.IGNORECASE)
        queries.extend(select_matches)
    
    return queries


def is_price_context(question, number_str):
    """Check if a number in the question should be treated as price or quantity.
    Returns True if price context is detected, False if it's quantity/instances.
    
    Rule: If the question doesn't explicitly indicate price using cost, dollar/dollars, 
    price, etc., consider it asking about quantity (instances).
    """
    question_lower = question.lower()
    
    # Check for explicit price indicators in the entire question
    price_keywords = ['dollar', 'dollars', '$', 'price', 'cost', 'costs', 'cent', 'cents', 'worth', 'valued', 'priced at', 'costing']
    
    # Check if any price keywords appear in the question
    has_price_keyword = any(keyword in question_lower for keyword in price_keywords)
    
    # Check for quantity/stock indicators (these suggest the number is NOT a price)
    quantity_keywords = ['left', 'remaining', 'in stock', 'available', 'instances', 'how many', 'quantity', 'stock', 'units', 'items']
    has_quantity_keyword = any(keyword in question_lower for keyword in quantity_keywords)
    
    # If quantity keywords are present, it's definitely quantity (not price)
    if has_quantity_keyword:
        return False
    
    # If price keywords are present, check context around the number
    if has_price_keyword:
        # Find the position of the number in the question
        num_pattern = r'\b' + re.escape(number_str) + r'\b'
        match = re.search(num_pattern, question_lower)
        
        if match:
            # Get context around the number (40 chars before and after)
            start = max(0, match.start() - 40)
            end = min(len(question_lower), match.end() + 40)
            context = question_lower[start:end]
            
            # Check if price keywords appear near the number
            if any(keyword in context for keyword in price_keywords):
                return True
    
    # Default: if no explicit price context, treat as quantity/instances
    return False


def extract_params_from_question_and_sql(question, sql_queries, role, customer_id=None):
    """Intelligently extract parameters from question and SQL queries.
    Returns a list of parameter tuples, one for each query.
    """
    all_params = []
    
    # Extract numbers from question
    numbers = extract_numbers_from_text(question)
    question_lower = question.lower()
    numbers_used = 0  # Track how many numbers we've used across all queries
    
    # Process each SQL query
    for sql in sql_queries:
        params = []
        
        # Count placeholders in this SQL query
        placeholder_count = sql.count('?')
        
        # For customer role, customer_id should be first parameter if needed
        if role == "customer" and customer_id and ("customer_id" in sql.lower() or "id = ?" in sql.lower()):
            params.append(customer_id)
            placeholder_count -= 1
        
        # Add extracted numbers as parameters (distribute across queries)
        # Use numbers in order, but only if we haven't used them all
        for i in range(numbers_used, min(numbers_used + placeholder_count, len(numbers))):
            num, num_type = numbers[i]
            
            # Check if this number should be treated as price or quantity
            # If it was explicitly tagged as 'price' from extract_numbers_from_text, it's already in cents
            # Otherwise, check the question context
            if num_type == 'price':
                # Already a price (from $, dollars, etc.) - already converted to cents, use as-is
                params.append(num)
            else:
                # Standalone number - check context to determine if price or quantity
                num_str = str(num)
                if is_price_context(question, num_str):
                    # Price context detected - convert dollars to cents for database comparison
                    params.append(num * 100)
                else:
                    # No price context - treat as quantity/instances
                    params.append(num)
            
            placeholder_count -= 1
        
        numbers_used += len(params) - (1 if role == "customer" and customer_id and ("customer_id" in sql.lower() or "id = ?" in sql.lower()) else 0)
        
        # If we still need more params, try to extract from question context
        # Extract limit numbers
        if placeholder_count > 0:
            limit_match = re.search(r'(?:limit|top|first|last)\s+(\d+)', question_lower)
            if limit_match:
                limit_val = int(limit_match.group(1))
                # Check if we already used this number
                if not any(p == limit_val for p in params):
                    params.append(limit_val)
                    placeholder_count -= 1
        
        # Extract price ranges (between X and Y, X to Y, etc.)
        if placeholder_count >= 2:
            # Pattern for ranges: "between 5 and 10", "5 to 10", "from 5 to 10 dollars", "5-10 dollars", etc.
            range_match = re.search(r'(?:between|from)?\s*\$?(\d+(?:\.\d+)?)(?:\s*(?:dollars?|bucks?))?\s+(?:and|to|-)\s+\$?(\d+(?:\.\d+)?)(?:\s*(?:dollars?|bucks?))?', question_lower)
            if range_match:
                num1 = float(range_match.group(1))
                num2 = float(range_match.group(2))
                # Ensure min is first, max is second
                min_val = min(num1, num2)
                max_val = max(num1, num2)
                # Check if these numbers are already used
                min_cents = int(min_val * 100)
                max_cents = int(max_val * 100)
                if not any(p == min_cents or p == max_cents or p == min_val or p == max_val for p in params):
                    # Check if this is a price context
                    match_text = range_match.group(0).lower()
                    if '$' in match_text or 'dollar' in match_text or 'buck' in match_text or is_price_context(question, str(int(min_val))):
                        # Price range - convert to cents (min first, max second)
                        params.append(min_cents)
                        params.append(max_cents)
                        placeholder_count -= 2
                    else:
                        # Quantity range
                        params.append(int(min_val) if min_val.is_integer() else min_val)
                        params.append(int(max_val) if max_val.is_integer() else max_val)
                        placeholder_count -= 2
        
        # Extract threshold numbers (if not already extracted)
        # Improved pattern to handle "under $2", "under 2 dollars", "under 2", etc.
        if placeholder_count > 0:
            # Pattern matches: "under $2", "under 2 dollars", "under 2", etc.
            threshold_match = re.search(r'(?:above|over|below|under|less|more|greater|at least|at most)\s+\$?(\d+(?:\.\d+)?)(?:\s*(?:dollars?|bucks?))?', question_lower)
            if threshold_match:
                threshold = float(threshold_match.group(1))
                threshold_cents = int(threshold * 100)
                # Check if we already used this number (check both cents and dollars versions)
                already_used = any(p == threshold_cents or p == int(threshold) or (isinstance(p, (int, float)) and abs(p - threshold) < 0.01) for p in params)
                if not already_used:
                    # Check if this is a price context
                    # If the match includes $ or dollars/bucks, it's definitely a price
                    match_text = threshold_match.group(0).lower()
                    if '$' in match_text or 'dollar' in match_text or 'buck' in match_text:
                        # Explicit price - convert to cents for database comparison
                        params.append(threshold_cents)
                    else:
                        # Check context to determine if price or quantity
                        threshold_str = str(int(threshold)) if threshold.is_integer() else str(threshold)
                        if is_price_context(question, threshold_str):
                            # Price context - convert to cents for database comparison
                            params.append(threshold_cents)
                        else:
                            # No price context - treat as quantity/instances
                            params.append(int(threshold) if threshold.is_integer() else threshold)
        
        all_params.append(tuple(params))
    
    return all_params


def add_to_history(question, sql_result, role):
    """Store only the last question for context (limited memory)."""
    global _last_question, _last_sql
    _last_question = question
    _last_sql = sql_result


def get_conversation_context():
    """Get the last question for context (limited to 1 question only)."""
    global _last_question, _last_sql
    if not _last_question:
        return ""
    
    context = f"\n--- PREVIOUS QUESTION (for context) ---\n"
    context += f"Previous question: {_last_question}\n"
    if _last_sql:
        context += f"Previous SQL: {_last_sql}\n"
    context += "--- END OF CONTEXT ---\n\n"
    return context


def clear_conversation_history():
    """Clear conversation history (e.g., on logout or role change)."""
    global _last_question, _last_sql
    _last_question = None
    _last_sql = None


def generate_sql_with_llm(question, role, customer_id=None):
    """Generate SQL using LLM - handles complex queries, typos, context, and all question types."""
    global _conversation_history
    
    try:
        if not load_model():
            raise RuntimeError("LLM model not available. Cannot generate SQL.")
    except Exception as e:
        error_msg = str(e).lower()
        if "token" in error_msg or "authentication" in error_msg or "401" in error_msg:
            print("\n" + "="*60)
            print("❌ Hugging Face Authentication Required")
            print("="*60)
            print()
            print("The app needs a Hugging Face token to access AI models.")
            print()
            print("📝 Quick Setup:")
            print("   1. Get your token: https://huggingface.co/settings/tokens")
            print("   2. Run: huggingface-cli login")
            print("   3. Paste your token when prompted")
            print()
            print("   Or set environment variable:")
            print("   export HF_TOKEN=your_token_here  # Linux/Mac")
            print("   set HF_TOKEN=your_token_here     # Windows CMD")
            print()
            print("="*60)
            print()
        raise
    
    # Correct typos in the question
    corrected_question = correct_typos(question)
    if corrected_question != question:
        print(f"💡 Corrected typos: '{question}' → '{corrected_question}'")
    
    schema = get_schema_info()
    schema_prompt = format_schema_prompt(schema)
    
    # Get conversation history for context
    conversation_context = get_conversation_context()
    
    # Build comprehensive prompt with CLEAR ROLE DISTINCTION
    role_context = ""
    if role == "customer":
        role_context = f"""ROLE: CUSTOMER (ID: {customer_id})
PERMISSIONS:
- ✅ CAN view ALL products (name, category, price, stock, description)
- ✅ CAN view ONLY YOUR OWN customer info (your name, email, phone, address)
- ❌ CANNOT view OTHER customers' data (this is PRIVATE)
- ❌ CANNOT see password_hash ever
- For customer data: ALWAYS filter by id = ? (your customer ID)"""
    else:
        role_context = """ROLE: ADMIN (Full Access)
PERMISSIONS:
- ✅ CAN view ALL products data
- ✅ CAN view ALL customers data (names, emails, phones, addresses)
- ✅ CAN run any SELECT query
- ❌ CANNOT see password_hash ever"""
    
    # Enhanced prompt with conversation context and comprehensive instructions
    prompt = f"""You are an expert SQL developer. Convert the natural language question into SQLite SQL query/queries.

{schema_prompt}

{role_context}
{conversation_context}
CRITICAL RULES:
- If the user asks MULTIPLE questions in one query, generate MULTIPLE SQL queries (one per question)
- If the user asks a SINGLE question, generate ONE SQL query
- Prices are stored in CENTS in the database (price_cents column stores integer cents)
- For price comparisons: Compare price_cents directly with the parameter (which is already in cents)
- Example: "products under $5" → WHERE price_cents < ? (parameter will be 500 cents)
- Example: "products between $5 and $10" → WHERE price_cents >= ? AND price_cents <= ? (parameters: 500, 1000)
- DO NOT divide price_cents by 100 anywhere - use price_cents directly in both SELECT and WHERE clauses
- When selecting price_cents, use: SELECT ..., price_cents, ... (NOT price_cents/100.0)
- Only generate SELECT queries (read-only)
- Do NOT include semicolons between queries - separate them with blank lines or numbers
- Use proper SQL functions: COUNT, SUM, AVG, MIN, MAX, GROUP BY, ORDER BY
- NEVER expose password_hash column
- For customer role: ONLY allow queries on their own data using WHERE id = {customer_id if role == 'customer' else 'any'}
- Use the previous question for context if user says "list them", "show it", etc.
- For multiple queries, format them clearly (e.g., "Query 1:", "Query 2:" or numbered list)
- ALWAYS use ? placeholders for ALL numeric values (prices, quantities, limits, thresholds, etc.) - NEVER hardcode numbers
- Return SQL queries only, no explanations, no markdown code blocks

EXAMPLES:

Admin: "how many customers are there?"
SQL: SELECT COUNT(*) as total_count FROM customers

Admin: "list all customers"
SQL: SELECT id, name, email, phone, address FROM customers

Customer: "show my info"
SQL: SELECT id, name, email, phone, address FROM customers WHERE id = {customer_id if role == 'customer' else '?'}

Admin: "show products under $50"
SQL: SELECT id, name, category, price_cents, stock_qty, description FROM products WHERE price_cents < ?

Admin: "show products between $5 and $10 dollars"
SQL: SELECT id, name, category, price_cents, stock_qty, description FROM products WHERE price_cents >= ? AND price_cents <= ?

Admin: "how many customers are there and what are the top 5 products?"
Query 1: SELECT COUNT(*) as total_count FROM customers
Query 2: SELECT p.name, SUM(oi.qty) as total_sold FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status != 'cancelled' GROUP BY p.id ORDER BY total_sold DESC LIMIT 5

Question: {corrected_question}

SQL Query:"""
    
    try:
        # Use Inference API with chat_completion
        try:
            # Use chat_completion method (works with Gemma and most chat models)
            response = _inference_client.chat_completion(
                model=MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=768,
                temperature=0.2,
                top_p=0.95,
            )
            
            # Extract the response content from ChatCompletionOutput object
            if hasattr(response, "choices") and len(response.choices) > 0:
                response = response.choices[0].message.content
            elif isinstance(response, dict) and "choices" in response:
                response = response["choices"][0]["message"]["content"]
            else:
                # Fallback: try to get content directly
                response = str(response)
                
        except Exception as e:
            print(f"❌ Error with Inference API: {e}")
            raise
        
        # Extract SQL from response (remove the prompt part)
        if "SQL Query:" in response:
            response = response.split("SQL Query:")[-1].strip()
        elif "SQL:" in response:
            response = response.split("SQL:")[-1].strip()
        
        sql_queries = extract_sql_from_response(response)
        
        if not sql_queries:
            print(f"⚠️  Could not extract SQL from LLM response. Response: {response[:200]}...")
            return None, None, None
        
        # Extract parameters intelligently for each query
        params_list = extract_params_from_question_and_sql(corrected_question, sql_queries, role, customer_id)
        
        # Return as list of (sql, params) tuples
        return sql_queries, params_list, "llm_generated"
    
    except Exception as e:
        print(f"❌ Error generating SQL with LLM: {e}")
        raise


def convert_nl_to_sql(nl_question, role, customer_id=None):
    """
    Convert natural language question to SQL using LLM ONLY.
    No rule-based fallback - LLM is required.
    Maintains conversation history for context-aware queries.
    Supports multiple queries for complex/nested questions.
    
    Args:
        nl_question: Natural language question (typos are automatically corrected)
        role: "admin" or "customer"
        customer_id: Customer ID if role is customer
    
    Returns:
        (sql_queries, params_list, intent_name) where:
        - sql_queries: list of SQL strings (or single string for backward compatibility)
        - params_list: list of parameter tuples (or single tuple for backward compatibility)
        - intent_name: string
        Returns (None, None, None) if generation fails
    """
    if not nl_question or not nl_question.strip():
        return None, None, None
    
    # Always use LLM - no fallback
    try:
        sql_queries, params_list, intent = generate_sql_with_llm(nl_question, role, customer_id)
        
        # Add to conversation history for context in follow-up questions
        if sql_queries:
            # Store first query for context (or combined if multiple)
            sql_for_history = sql_queries[0] if isinstance(sql_queries, list) else sql_queries
            add_to_history(nl_question, sql_for_history, role)
        
        return sql_queries, params_list, intent
    except Exception as e:
        print(f"❌ Failed to generate SQL: {e}")
        return None, None, None


def get_example_questions(role):
    """Get example questions for a role - tailored to database schema."""
    if role == "admin":
        # ADMIN: Can see ALL data (customers + products)
        return [
            "How many customers are there?",
            "List all customers with their jobs",
            "Show customers from New York",
            "What is the average age of customers?",
            "How many male vs female customers?",
            "Which customers are Software Engineers?",
            "How many products are there?",
            "Show products over $1000",
            "What's the most expensive product?",
            "Show Electronics products",
        ]
    else:
        # CUSTOMER: Can ONLY see own data + all products (NOT other customers)
        return [
            "Show my info",
            "What is my email and phone?",
            "What city am I from?",
            "How many products are there?",
            "List all products",
            "Show products under $500",
            "What products are in Electronics?",
            "Which items are out of stock?",
            "Show me the cheapest products",
            "What categories are available?",
        ]
