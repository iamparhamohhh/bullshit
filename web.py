#!/usr/bin/env python3
"""
Web UI for NL → SQL App
Run with: python web.py
"""
import sys
import os
import signal
from flask import Flask, render_template, request, jsonify, session
from datetime import datetime

# Check Python version
if sys.version_info < (3, 8):
    print("❌ Error: Python 3.8 or higher is required.")
    sys.exit(1)

# Import app modules
try:
    from app.db import init_and_seed, get_connection
    from app.auth import get_all_customers, authenticate_customer, get_customer_by_id
    from app.llm_nl2sql import convert_nl_to_sql, get_example_questions, clear_conversation_history, load_model
    from app.policy import validate_read_only, enforce_role_constraints
    from app.render import format_value, cents_to_dollars
    from app.explain import explain_results
except ImportError as e:
    print(f"❌ Error importing modules: {e}")
    print("Make sure all dependencies are installed: pip install -r requirements.txt")
    sys.exit(1)

app = Flask(__name__)
app.secret_key = os.urandom(24)  # For session management

# In-memory chat history storage (per role)
chat_history = {
    'admin': [],
    'customer': {}
}

def init_app():
    """Initialize database and LLM."""
    print("📊 Initializing database...")
    try:
        init_and_seed()
        print("✓ Database ready!")
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return False
    
    print("🤖 Connecting to AI model (online mode)...")
    try:
        load_model()
        print("✓ AI model ready!")
    except Exception as e:
        print(f"⚠️  Warning: {e}")
        print("   The app will try to continue...")
    
    return True

@app.route('/')
def index():
    """Home page - role selection."""
    session.clear()  # Clear any previous session
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    """Handle login (admin or customer)."""
    data = request.json
    role = data.get('role')
    
    if role == 'admin':
        session['role'] = 'admin'
        session['user_id'] = None
        session['user_name'] = 'Admin'
        return jsonify({'success': True, 'redirect': '/admin'})
    
    elif role == 'customer':
        customer_id = data.get('customer_id')
        password = data.get('password', 'pass123')
        
        customer = authenticate_customer(customer_id, password)
        if customer:
            session['role'] = 'customer'
            session['user_id'] = customer['id']
            session['user_name'] = customer['name']
            # Initialize customer chat history if needed
            if customer['id'] not in chat_history['customer']:
                chat_history['customer'][customer['id']] = []
            return jsonify({'success': True, 'redirect': '/customer'})
        else:
            return jsonify({'success': False, 'error': 'Invalid customer ID or password'})
    
    return jsonify({'success': False, 'error': 'Invalid role'})

@app.route('/admin')
def admin():
    """Admin chat interface."""
    if session.get('role') != 'admin':
        return render_template('index.html', error='Please login as admin')
    return render_template('chat.html', role='admin', user_name=session.get('user_name', 'Admin'))

@app.route('/customer')
def customer():
    """Customer chat interface."""
    if session.get('role') != 'customer':
        return render_template('index.html', error='Please login as customer')
    return render_template('chat.html', role='customer', user_name=session.get('user_name', 'Customer'))

@app.route('/api/customers')
def api_customers():
    """Get list of customers for login dropdown."""
    customers = get_all_customers()
    return jsonify([{'id': c['id'], 'name': c['name'], 'city': c['city'], 'job': c['job']} for c in customers])

@app.route('/api/chat/history')
def get_chat_history():
    """Get chat history for current user."""
    role = session.get('role')
    if not role:
        return jsonify([])
    
    if role == 'admin':
        return jsonify(chat_history['admin'])
    else:
        user_id = session.get('user_id')
        if user_id and user_id in chat_history['customer']:
            return jsonify(chat_history['customer'][user_id])
        return jsonify([])

@app.route('/api/chat/clear', methods=['POST'])
def clear_chat():
    """Clear chat history for current user."""
    role = session.get('role')
    if role == 'admin':
        chat_history['admin'] = []
        clear_conversation_history()
    else:
        user_id = session.get('user_id')
        if user_id and user_id in chat_history['customer']:
            chat_history['customer'][user_id] = []
        clear_conversation_history()
    return jsonify({'success': True})

@app.route('/api/query', methods=['POST'])
def query():
    """Handle natural language query."""
    if 'role' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.json
    question = data.get('question', '').strip()
    
    if not question:
        return jsonify({'error': 'Question is required'}), 400
    
    role = session.get('role')
    customer_id = session.get('user_id')
    
    try:
        # Convert NL to SQL
        sql_result, params_result, intent_name = convert_nl_to_sql(question, role, customer_id)
        
        if not sql_result:
            return jsonify({
                'error': "I don't understand that question. Try rephrasing it.",
                'question': question
            }), 400
        
        # Handle both single and multiple queries
        if isinstance(sql_result, list):
            sql_queries = sql_result
            params_list = params_result if isinstance(params_result, list) else [params_result] * len(sql_queries)
        else:
            sql_queries = [sql_result]
            params_list = [params_result] if params_result else [()]
        
        # Execute queries and collect results
        all_results = []
        for sql, params in zip(sql_queries, params_list):
            # Validate query
            is_valid, error = validate_read_only(sql)
            if not is_valid:
                all_results.append({
                    'sql': sql,
                    'error': f'Security Error: {error}',
                    'rows': None
                })
                continue
            
            is_allowed, error = enforce_role_constraints(sql, role, customer_id)
            if not is_allowed:
                all_results.append({
                    'sql': sql,
                    'error': f'Access Denied: {error}',
                    'rows': None
                })
                continue
            
            # Execute query
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                column_names = [description[0] for description in cursor.description] if cursor.description else []
                conn.close()
                
                # Format rows for JSON
                formatted_rows = []
                for row in rows:
                    formatted_row = {}
                    for col in column_names:
                        formatted_row[col] = format_value(row[col], col)
                    formatted_rows.append(formatted_row)
                
                # Generate explanation
                explanation = explain_results(rows, column_names, intent_name, sql, role) if rows else "No results found."
                
                all_results.append({
                    'sql': sql,
                    'params': params,
                    'rows': formatted_rows,
                    'columns': column_names,
                    'explanation': explanation,
                    'error': None
                })
            except Exception as e:
                all_results.append({
                    'sql': sql,
                    'error': f'Query Error: {str(e)}',
                    'rows': None
                })
        
        # Save to chat history
        chat_entry = {
            'question': question,
            'timestamp': datetime.now().isoformat(),
            'results': all_results
        }
        
        if role == 'admin':
            chat_history['admin'].append(chat_entry)
        else:
            if customer_id not in chat_history['customer']:
                chat_history['customer'][customer_id] = []
            chat_history['customer'][customer_id].append(chat_entry)
        
        return jsonify({
            'success': True,
            'results': all_results
        })
    
    except Exception as e:
        return jsonify({
            'error': f'Error processing query: {str(e)}',
            'question': question
        }), 500

@app.route('/api/examples')
def get_examples():
    """Get example questions for current role."""
    role = session.get('role')
    if not role:
        return jsonify([])
    examples = get_example_questions(role)
    return jsonify(examples)

@app.route('/logout')
def logout():
    """Logout and clear session."""
    session.clear()
    return jsonify({'success': True, 'redirect': '/'})

# Global variable to track Ctrl+C presses
_ctrl_c_count = 0

def signal_handler(sig, frame):
    """Handle Ctrl+C - require two presses to exit."""
    global _ctrl_c_count
    _ctrl_c_count += 1
    
    if _ctrl_c_count == 1:
        print("\n⚠️  Press Ctrl+C again to stop the server (or wait 2 seconds to reset)")
        print("   (You can use Ctrl+C normally in other apps - it won't affect the server)")
        # Reset counter after 2 seconds
        import threading
        def reset_counter():
            import time
            time.sleep(2)
            global _ctrl_c_count
            _ctrl_c_count = 0
        threading.Thread(target=reset_counter, daemon=True).start()
    else:
        print("\n\n🛑 Stopping server...")
        sys.exit(0)

if __name__ == '__main__':
    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    
    print("="*60)
    print("NL → SQL Web App")
    print("Powered by Llama 3.1 70B - Online Mode")
    print("="*60)
    print()
    
    if init_app():
        print()
        print("🌐 Starting web server...")
        print("   Open your browser to: http://localhost:5000")
        print("   Press Ctrl+C twice (or wait 2 seconds between presses) to stop")
        print("   Note: Ctrl+C in other apps won't affect this server")
        print()
        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        print("❌ Failed to initialize app")
        sys.exit(1)

