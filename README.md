# NL → SQL (Read-Only) Web Application

A lightweight web application that converts natural language questions into SQL queries using Hugging Face's online LLM API. Ask questions in plain English and get SQL results instantly through a beautiful web interface!

**✨ Optimized for portability - only ~300KB project size! Uses online LLM only - no heavy downloads needed.**

## 🚀 Quick Start

### **Linux/Mac:**

```bash
# First time setup
./setup_venv.sh    # Creates virtual environment and installs dependencies
python login_hf.py # Authenticate with Hugging Face

# Run the app
./run.sh           # Automatically handles everything
```

### **Windows:**

```cmd
REM First time setup
setup_venv.bat     # Creates virtual environment and installs dependencies
python login_hf.py # Authenticate with Hugging Face

REM Run the app
run.bat            # Automatically handles everything
```

**Then open your browser to: http://localhost:5000**

**That's it!** The app uses online mode only - no model download needed (only ~5MB dependencies)!

**💡 Tip:** Works great in VSCode! Open the integrated terminal (Ctrl+`) and run the commands above.

**📖 For detailed instructions, see `RUN_GUIDE.txt`**

---

## 📋 What This App Does

- **Natural Language to SQL**: Ask questions in plain English like "Show me all customers" or "What are the top 5 products?"
- **Complex Queries**: Ask multiple questions at once: "How many customers are there and what are the top 5 products?"
- **Role-Based Access**: Login as Admin (full access) or Customer (limited to your own data)
- **Smart LLM**: Uses advanced AI models to understand your questions and generate accurate SQL
- **Auto-Database**: Creates and populates a sample e-commerce database automatically

---

## ✅ Prerequisites

Before you begin, make sure you have:

1. **Python 3.8 or higher**
   - Check your version: `python --version` or `python3 --version`
   - Download from: https://www.python.org/downloads/
   - ⚠️ **Important**: During installation on Windows, check "Add Python to PATH"

2. **Internet Connection**
   - Required for downloading dependencies
   - Required for Hugging Face authentication
   - Required if using online mode (recommended)

3. **Hugging Face Account** (free)
   - Sign up at: https://huggingface.co/join
   - Get your token at: https://huggingface.co/settings/tokens

---

## 🛠️ Installation & Setup

### Step 1: Install Python Dependencies

**Recommended: Use Virtual Environment** (prevents system conflicts)

**Linux/Mac (Automatic):**
```bash
./setup_venv.sh
source venv/bin/activate
```

**Linux/Mac (Manual):**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Windows:**
```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Alternative: System-wide Installation** (not recommended on Linux)
```bash
pip3 install -r requirements.txt
# If you get "externally-managed-environment" error, use virtual environment instead
```

**What this installs:**
- Hugging Face Hub (for online LLM API access)
- Flask (for web framework if needed)
- Other lightweight dependencies

⏱️ **This takes only 10-30 seconds** - much faster than before!

⚠️ **Important:** 
- On modern Linux systems, you may need to use a virtual environment
- If you see "externally-managed-environment" error, use `./setup_venv.sh`
- After setup, always activate venv: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)

---

### Step 2: Authenticate with Hugging Face

You need a Hugging Face token to access the AI models. This is free and takes 2 minutes.

1. **Get your token:**
   - Go to: https://huggingface.co/settings/tokens
   - Click "New token"
   - Name it (e.g., "sql-app")
   - Copy the token (starts with `hf_...`)

2. **Login using the provided script:**
   ```bash
   python login_hf.py
   ```
   - Paste your token when prompted
   - Press Enter

**Alternative methods:**
- **Using Hugging Face CLI:**
  ```bash
  huggingface-cli login
  ```
- **Set environment variable:**
  - **Windows (CMD):** `set HF_TOKEN=your_token_here`
  - **Windows (PowerShell):** `$env:HF_TOKEN="your_token_here"`
  - **Linux/Mac:** `export HF_TOKEN=your_token_here`

---

### Step 3: (Optional) Configure Settings

**The app uses Online Mode only** - no configuration needed!

If you want to customize the model, create a `.env` file:
```bash
# Create .env file with:
HF_MODEL_NAME=meta-llama/Llama-3.1-70B-Instruct
HF_TOKEN=your_token_here  # Optional if already logged in
```

**Default Settings:**
- ✅ Uses Hugging Face Inference API (online only)
- ✅ No model download required
- ✅ Fast setup and startup (~10-30 seconds)
- ✅ Requires internet connection
- ✅ Project size: Only ~300KB (excluding venv)

---

## 🎮 Running the App

**Simplest Way:**

**Linux/Mac:**
```bash
./run.sh  # Automatically handles virtual environment
```

**Windows:**
```cmd
run.bat   # Automatically handles virtual environment
```

**Manual Way (all platforms):**
```bash
# Activate virtual environment first
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Then run
python web.py
```

**💡 VSCode Tip:** Use the integrated terminal (Ctrl+` or View → Terminal) for seamless development.

### What Happens on First Run:

1. ✅ **Database Creation**: Automatically creates `store.db` with sample data
   - 50 customers
   - 100 products across 6 categories
   - Sample orders and order items

2. ✅ **Online Connection**: Connects to Hugging Face API
   - **No download needed!** (Online mode only)
   - Fast connection, ready in seconds
   - Requires internet connection

3. ✅ **Web Server**: Starts Flask development server on port 5000

4. ✅ **Ready to Use**: Open http://localhost:5000 in your browser and start asking questions!

**Note:** Press Ctrl+C twice in the terminal to stop the server (prevents accidental exits).

---

## 💡 Example Usage

### As Admin (Full Access):

Ask questions like:
- "How many customers are there?"
- "Show all customers"
- "What are the top 5 best-selling products?"
- "How many customers are there and what are the top 5 products?"

### As Customer (Limited Access):

Ask questions like:
- "Show my info"
- "How much have I spent total?"
- "List products under $50"
- "What products are in Electronics category?"

### Complex Questions (Multiple Queries):

The app automatically handles multiple questions in one query:
- "How many customers are there and what are the top 5 products?"
- "Show all customers and list all products"
- "What's the total revenue and which products have low stock?"

The app will automatically split these into multiple SQL queries and show results for each!

---

## 🔧 Configuration Options

### Using `.env` File (Recommended)

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your preferred settings:
   ```ini
   # Use online API (no download needed)
   USE_ONLINE_API=true
   
   # Choose your model
   HF_MODEL_NAME=meta-llama/Llama-3.1-70B-Instruct
   
   # Your Hugging Face token (optional if already logged in)
   # HF_TOKEN=your_token_here
   ```

### Using Environment Variables

**Windows (CMD):**
```cmd
set USE_ONLINE_API=true
set HF_MODEL_NAME=meta-llama/Llama-3.1-8B-Instruct
python web.py
```

**Windows (PowerShell):**
```powershell
$env:USE_ONLINE_API="true"
$env:HF_MODEL_NAME="meta-llama/Llama-3.1-8B-Instruct"
python web.py
```

**Linux/Mac:**
```bash
export USE_ONLINE_API=true
export HF_MODEL_NAME=meta-llama/Llama-3.1-8B-Instruct
python3 web.py
```

### Available Models (Online API)

- `meta-llama/Llama-3.1-70B-Instruct` - **Best quality** (recommended, default)
- `meta-llama/Llama-3.1-8B-Instruct` - Good balance, faster
- `Qwen/Qwen2.5-72B-Instruct` - Excellent for SQL generation
- `mistralai/Mixtral-8x7B-Instruct-v0.1` - Great mixture of experts

---

## 🗄️ Database Schema

The app uses SQLite with these tables:

- **customers**: id, name, email, phone, city, job, age, gender
- **products**: id, name, category, price_cents, stock_qty, description
- **orders**: id, customer_id, order_date, status
- **order_items**: order_id, product_id, qty, price_cents_at_purchase

**Default Login:**
- All seeded customers use password: `pass123`
- Customer IDs: 1-50

---

## 🛡️ Security Features

- ✅ **Read-Only**: Only SELECT queries allowed (no data modification)
- ✅ **Role-Based Access**: Customers can only see their own data
- ✅ **SQL Injection Protection**: All queries are parameterized
- ✅ **Policy Validation**: Every query is validated before execution

---

## 📁 Project Structure

```
SQL-Project-UI/
├── web.py               # Web application entry point
├── login_hf.py          # Hugging Face authentication script
├── config.py            # Configuration management
├── requirements.txt     # Python dependencies
├── setup_venv.sh        # Linux/Mac setup script
├── setup_venv.bat       # Windows setup script
├── run.sh               # Linux/Mac run script
├── run.bat              # Windows run script
├── RUN_GUIDE.txt        # Quick start guide
├── README.md            # Complete documentation
├── store.db             # Database (auto-created, gitignored)
├── app/                  # Application modules
│   ├── __init__.py
│   ├── db.py            # Database operations
│   ├── auth.py          # Authentication
│   ├── llm_nl2sql.py    # LLM-based NL→SQL conversion
│   ├── policy.py        # Security policies
│   ├── render.py        # Table formatting
│   └── explain.py       # Result explanations
├── templates/           # HTML templates
│   ├── index.html       # Login page
│   └── chat.html        # Chat interface
└── static/              # CSS and JavaScript
    ├── css/
    │   └── style.css
    └── js/
        ├── login.js
        └── chat.js
```

---

## ❗ Troubleshooting

### "Python not found" or "python: command not found"

**Solution:**
- Make sure Python is installed: https://www.python.org/downloads/
- On Windows: Check "Add Python to PATH" during installation
- Try `python3` instead of `python` on Linux/Mac
- Restart your terminal after installing Python

---

### "pip: command not found"

**Solution:**
- Try `pip3` instead of `pip` on Linux/Mac
- Or use: `python -m pip install -r requirements.txt`
- Or use: `python3 -m pip install -r requirements.txt`

---

### "LLM dependencies required" or "ModuleNotFoundError"

**Solution:**
```bash
pip install -r requirements.txt
```

Or use the setup script:
- Windows: `setup_venv.bat`
- Linux/Mac: `./setup_venv.sh`

---

### "Hugging Face authentication" error

**Solution:**
1. Get your token: https://huggingface.co/settings/tokens
2. Login using the provided script: `python login_hf.py`
   - Or use: `huggingface-cli login`
3. Paste your token when prompted

**Or set environment variable:**
- Windows (CMD): `set HF_TOKEN=your_token_here`
- Windows (PowerShell): `$env:HF_TOKEN="your_token_here"`
- Linux/Mac: `export HF_TOKEN=your_token_here`

---

### "Model download is slow" or "Downloading model..."

**Note:** This app now uses online mode only - no downloads needed! If you see this error, it means you're using an old version. Make sure you have the latest code.

---

### "Database errors" or "SQLite error"

**Solution:**
Delete the database file and restart:
```bash
# Delete store.db
rm store.db        # Linux/Mac
del store.db       # Windows CMD
Remove-Item store.db  # Windows PowerShell
```

The app will recreate it automatically on next run.

---

### "Permission denied" (Linux/Mac)

**Solution:**
- Use `python3` instead of `python`
- Use `pip3` instead of `pip`
- Don't use `sudo` - install in user space or use virtual environment

---

### App runs but shows "I don't understand that question"

**This is normal!** The LLM might not understand some questions. Try:
- Rephrasing your question
- Using simpler language
- Asking one question at a time
- Check the example questions shown when you type `help`

---

### "Connection error" or "API error"

**Solution:**
- Check your internet connection
- Verify your Hugging Face token is valid: `huggingface-cli login`
- Wait a few minutes and try again (rate limiting)
- Check if the model name is correct in your `.env` file

---

## 🎯 Quick Reference

**Run the app:**
```bash
python web.py
```

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Login to Hugging Face:**
```bash
python login_hf.py
# Or: huggingface-cli login
```

**Use online mode (no download):**
```bash
# Create .env file with: USE_ONLINE_API=true
python web.py
```

**Stop the server:**
- Press Ctrl+C twice in the terminal (prevents accidental exits)

---

## 📚 Additional Resources

- **Quick Start Guide**: See `RUN_GUIDE.txt` for simple instructions
- **Hugging Face Docs**: https://huggingface.co/docs
- **Python Docs**: https://docs.python.org/

---

## 🤝 Support

If you encounter issues not covered here:

1. Check the error message - it usually tells you what's wrong
2. Verify all prerequisites are met
3. Make sure you followed the setup steps
4. Try deleting `store.db` and restarting
5. Check that your Hugging Face token is valid

---

## 📝 License

This is a demonstration project. Feel free to use and modify as needed.

---

## 🎉 You're All Set!

Once you've completed the setup, just run:

```bash
./run.sh      # Linux/Mac
run.bat       # Windows
```

Or manually:
```bash
python web.py
```

Then open http://localhost:5000 in your browser and start asking questions! The app will handle everything else automatically.

**Happy querying!** 🚀
