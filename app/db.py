"""
Database module: schema creation and seeding.
Two tables: customers and products.
"""
import sqlite3
import os
from datetime import datetime, timedelta
import random
import hashlib
import sys
from pathlib import Path

# Import config if available, otherwise use default
try:
    from config import DB_PATH
except ImportError:
    # Fallback to default if config.py doesn't exist
    DB_PATH = os.getenv("DB_PATH", "store.db")


def get_connection():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create database schema if it doesn't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Drop old tables for clean schema
    cursor.execute("DROP TABLE IF EXISTS order_items")
    cursor.execute("DROP TABLE IF EXISTS orders")
    cursor.execute("DROP TABLE IF EXISTS categories")
    cursor.execute("DROP TABLE IF EXISTS products")
    cursor.execute("DROP TABLE IF EXISTS customers")
    
    # CUSTOMERS table - with city, job, age, gender
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            city TEXT NOT NULL,
            job TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    
    # PRODUCTS table - with realistic prices
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price_cents INTEGER NOT NULL,
            stock_qty INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL
        )
    """)
    
    # Create indexes for performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products(category)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_price ON products(price_cents)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_city ON customers(city)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_job ON customers(job)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_age ON customers(age)")
    
    conn.commit()
    conn.close()


def hash_password(password):
    """Hash a password with salt."""
    salt = "fixed_salt_for_demo"
    return hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt


def seed_db():
    """Seed database with realistic data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if already seeded
    cursor.execute("SELECT COUNT(*) as count FROM customers")
    if cursor.fetchone()["count"] > 0:
        conn.close()
        return
    
    # =====================
    # SEED 50 CUSTOMERS
    # =====================
    first_names_male = ["James", "Michael", "Robert", "David", "William", "Richard", "Joseph", 
                        "Thomas", "Christopher", "Daniel", "Matthew", "Anthony", "Mark", "Steven",
                        "Andrew", "Joshua", "Kevin", "Brian", "Edward", "Ronald", "Timothy", 
                        "Jason", "Jeffrey", "Ryan", "Jacob"]
    
    first_names_female = ["Mary", "Patricia", "Jennifer", "Linda", "Barbara", "Elizabeth", "Susan",
                          "Jessica", "Sarah", "Karen", "Lisa", "Nancy", "Betty", "Margaret",
                          "Sandra", "Ashley", "Kimberly", "Emily", "Donna", "Michelle", "Dorothy",
                          "Carol", "Amanda", "Melissa", "Deborah"]
    
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
                  "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
                  "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
                  "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark",
                  "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King",
                  "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores", "Green",
                  "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
                  "Carter", "Roberts"]
    
    cities = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
              "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville",
              "Fort Worth", "Columbus", "Charlotte", "Seattle", "Denver", "Boston",
              "Detroit", "Nashville", "Portland", "Las Vegas", "Memphis", "Louisville",
              "Baltimore", "Milwaukee", "Albuquerque", "Tucson", "Fresno", "Sacramento"]
    
    jobs = ["Software Engineer", "Teacher", "Nurse", "Accountant", "Marketing Manager",
            "Sales Representative", "Doctor", "Lawyer", "Graphic Designer", "Data Analyst",
            "Project Manager", "Financial Advisor", "HR Manager", "Electrician", "Plumber",
            "Chef", "Pharmacist", "Architect", "Civil Engineer", "Dentist",
            "Real Estate Agent", "Consultant", "Writer", "Photographer", "Mechanic",
            "Police Officer", "Firefighter", "Pilot", "Veterinarian", "Professor"]
    
    customers_data = []
    for i in range(50):
        # Alternate genders
        if i % 2 == 0:
            gender = "Male"
            first = random.choice(first_names_male)
        else:
            gender = "Female"
            first = random.choice(first_names_female)
        
        last = last_names[i % len(last_names)]
        name = f"{first} {last}"
        email = f"{first.lower()}.{last.lower()}{i}@email.com"
        phone = f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}"
        city = random.choice(cities)
        job = random.choice(jobs)
        age = random.randint(22, 65)
        pwd_hash = hash_password("pass123")
        customers_data.append((name, email, phone, city, job, age, gender, pwd_hash))
    
    cursor.executemany(
        "INSERT INTO customers (name, email, phone, city, job, age, gender, password_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        customers_data
    )
    
    # =====================
    # SEED 100 PRODUCTS WITH REALISTIC PRICES
    # =====================
    categories_products = {
        "Electronics": [
            ("MacBook Pro 16\"", 199900, 12, "Apple M3 Pro chip, 16GB RAM, 512GB SSD, stunning Retina display"),
            ("MacBook Air 13\"", 99900, 20, "Apple M2 chip, 8GB RAM, 256GB SSD, lightweight design"),
            ("Dell XPS 15", 149900, 8, "Intel Core i7, 32GB RAM, 1TB SSD, 4K OLED display"),
            ("HP Spectre x360", 129900, 10, "2-in-1 convertible laptop, Intel i7, 16GB RAM"),
            ("Gaming PC RTX 4080", 229900, 5, "Custom built gaming desktop with RTX 4080, 64GB RAM"),
            ("iPhone 15 Pro Max", 99900, 25, "256GB, Titanium design, A17 Pro chip, 5x optical zoom"),
            ("iPhone 15", 69900, 35, "128GB, Dynamic Island, A16 Bionic chip"),
            ("Samsung Galaxy S24 Ultra", 109900, 18, "512GB, S Pen included, 200MP camera"),
            ("Google Pixel 8 Pro", 89900, 22, "256GB, Best-in-class camera, 7 years of updates"),
            ("iPad Pro 12.9\"", 94900, 15, "M2 chip, 256GB, Liquid Retina XDR display"),
            ("Samsung 65\" OLED TV", 149900, 8, "4K OLED, Smart TV, Dolby Atmos"),
            ("LG 55\" OLED TV", 109900, 12, "4K OLED, webOS, Perfect blacks"),
            ("Sony WH-1000XM5", 34900, 40, "Premium noise-cancelling headphones, 30hr battery"),
            ("AirPods Pro 2", 19900, 50, "Active noise cancellation, spatial audio, USB-C"),
            ("Apple Watch Ultra 2", 69900, 18, "49mm titanium, GPS + Cellular, adventure ready"),
            ("USB-C Cable", 899, 100, "6ft braided cable, fast charging compatible"),
            ("Phone Case", 1999, 80, "Clear protective case with shock absorption"),
            ("Screen Protector", 999, 120, "Tempered glass, 9H hardness, easy installation"),
            ("Wireless Mouse", 2999, 60, "Ergonomic design, 2.4GHz wireless, 12 months battery"),
            ("Keyboard", 4999, 45, "Mechanical keyboard, RGB backlight, USB-C"),
        ],
        "Clothing": [
            ("Canada Goose Parka", 99900, 8, "Expedition Parka, -30°C rating, coyote fur hood"),
            ("North Face Down Jacket", 24900, 25, "700-fill down, waterproof, packable"),
            ("Levi's 501 Original Jeans", 7900, 60, "Classic straight fit, 100% cotton denim"),
            ("Nike Air Jordan 1 High", 14900, 20, "Retro basketball shoes, leather upper"),
            ("Adidas Ultraboost 23", 15900, 35, "Running shoes with Boost midsole, Primeknit upper"),
            ("Ralph Lauren Polo Shirt", 8900, 45, "Classic fit, cotton mesh, signature pony"),
            ("Hugo Boss Suit", 69900, 10, "Slim fit wool suit, Italian craftsmanship"),
            ("Gucci Belt", 34900, 15, "GG buckle, genuine leather, made in Italy"),
            ("Ray-Ban Aviators", 13900, 40, "Classic aviator sunglasses, polarized lenses"),
            ("Burberry Trench Coat", 179900, 5, "Heritage trench, gabardine cotton, check lining"),
            ("Patagonia Fleece Jacket", 11900, 30, "Better Sweater, recycled polyester"),
            ("Tommy Hilfiger Hoodie", 6900, 50, "Classic pullover, cotton blend"),
            ("Calvin Klein Underwear Pack", 3500, 80, "3-pack cotton stretch boxers"),
            ("Timberland Boots", 14900, 25, "6-inch premium waterproof boots"),
            ("Columbia Winter Jacket", 19900, 20, "Omni-Heat thermal reflective"),
            ("Basic T-Shirt", 999, 150, "100% cotton, comfortable fit, multiple colors"),
            ("Cotton Socks Pack", 699, 200, "6-pack, breathable, cushioned sole"),
            ("Baseball Cap", 1299, 90, "Adjustable, classic design, multiple colors"),
            ("Canvas Belt", 899, 100, "Adjustable, durable canvas, brass buckle"),
            ("Flip Flops", 499, 180, "Comfortable rubber sole, adjustable straps"),
        ],
        "Books": [
            ("Clean Code by Robert Martin", 3999, 45, "A handbook of agile software craftsmanship"),
            ("The Pragmatic Programmer", 4499, 40, "Your journey to mastery, 20th anniversary edition"),
            ("System Design Interview", 3299, 55, "An insider's guide by Alex Xu"),
            ("Cracking the Coding Interview", 2999, 60, "189 programming questions and solutions"),
            ("Designing Data-Intensive Apps", 4999, 35, "The big ideas behind reliable systems"),
            ("Introduction to Algorithms", 8999, 25, "MIT Press, comprehensive textbook"),
            ("Atomic Habits by James Clear", 2299, 80, "Tiny changes, remarkable results"),
            ("The Psychology of Money", 1999, 70, "Timeless lessons on wealth and happiness"),
            ("Sapiens by Yuval Harari", 1899, 65, "A brief history of humankind"),
            ("Steve Jobs Biography", 2999, 50, "By Walter Isaacson, authorized biography"),
            ("The Lean Startup", 2499, 55, "How entrepreneurs use innovation"),
            ("Zero to One by Peter Thiel", 2299, 60, "Notes on startups and how to build the future"),
            ("Dune by Frank Herbert", 1599, 75, "Science fiction masterpiece"),
            ("1984 by George Orwell", 1299, 90, "Classic dystopian novel"),
            ("The Great Gatsby", 1199, 85, "F. Scott Fitzgerald's American classic"),
            ("Notebook", 299, 200, "College ruled, 100 pages, spiral bound"),
            ("Pen Set", 499, 150, "5-pack ballpoint pens, assorted colors"),
            ("Bookmark", 199, 300, "Decorative bookmark, tassel design"),
            ("Reading Glasses", 999, 80, "Blue light blocking, adjustable nose pads"),
            ("Book Light", 899, 60, "LED clip-on light, adjustable brightness"),
        ],
        "Home & Kitchen": [
            ("Dyson V15 Vacuum", 64900, 15, "Detect Absolute, laser dust detection"),
            ("Dyson Airwrap Complete", 49900, 12, "Multi-styler with attachments"),
            ("KitchenAid Stand Mixer", 37900, 20, "Artisan series, 5-quart, tilt-head"),
            ("Vitamix Blender A3500", 54900, 10, "Ascent series, touchscreen, self-cleaning"),
            ("Nespresso Vertuo Plus", 14900, 30, "Coffee and espresso maker with milk frother"),
            ("Breville Espresso Machine", 59900, 8, "Barista Express, built-in grinder"),
            ("Le Creuset Dutch Oven", 32900, 18, "5.5 qt, enameled cast iron, flame color"),
            ("All-Clad Cookware Set", 69900, 10, "10-piece stainless steel, tri-ply bonded"),
            ("Roomba j7+", 69900, 12, "Self-emptying robot vacuum, obstacle avoidance"),
            ("Instant Pot Duo", 7999, 45, "7-in-1 pressure cooker, 6-quart"),
            ("Ninja Air Fryer", 10999, 35, "XL 5.5-quart, digital, one-touch programs"),
            ("Casper Original Mattress Queen", 109900, 8, "Memory foam, zoned support"),
            ("Purple Mattress Queen", 129900, 6, "GelFlex Grid, temperature neutral"),
            ("Dyson Pure Cool", 44900, 14, "Air purifier + fan, HEPA filter"),
            ("Philips Hue Starter Kit", 16999, 25, "4 smart bulbs + bridge, 16 million colors"),
            ("Coffee Mug", 599, 100, "Ceramic, 12oz, dishwasher safe"),
            ("Kitchen Towels Set", 899, 120, "6-pack, 100% cotton, absorbent"),
            ("Dish Soap", 399, 200, "16oz, grease-cutting formula"),
            ("Sponge Set", 299, 250, "3-pack, non-scratch, long-lasting"),
            ("Trash Bags", 599, 180, "13-gallon, 45-count, drawstring"),
        ],
        "Sports & Outdoors": [
            ("Peloton Bike+", 199900, 5, "Premium indoor cycling, rotating screen"),
            ("NordicTrack Treadmill", 149900, 8, "Commercial 2950, incline training"),
            ("Bowflex SelectTech Dumbbells", 44900, 15, "Adjustable 5-52.5 lbs each"),
            ("Theragun Pro", 49900, 20, "Percussion massage device, 6 attachments"),
            ("Yeti Cooler 45", 27900, 25, "Tundra 45, rotomolded, bear-resistant"),
            ("REI Co-op Tent", 37900, 12, "Half Dome SL 2+, 3-season backpacking"),
            ("Patagonia Backpack 30L", 11900, 30, "Black Hole pack, recycled materials"),
            ("Trek Mountain Bike", 129900, 6, "Marlin 7, hardtail, 29\" wheels"),
            ("Specialized Road Bike", 169900, 4, "Allez Sport, carbon fork, Shimano"),
            ("Garmin Fenix 7", 59900, 18, "GPS multisport watch, solar charging"),
            ("Oakley Prizm Goggles", 18900, 25, "Flight Deck, snow goggles"),
            ("Burton Snowboard", 42900, 10, "Custom Flying V, all-mountain"),
            ("Callaway Golf Set", 109900, 8, "Strata complete set, 12-piece"),
            ("TaylorMade Driver", 47900, 15, "Stealth 2, carbon face"),
            ("Wilson Tennis Racket", 19900, 22, "Blade 98, pro performance"),
            ("Yoga Mat", 1999, 80, "Non-slip, 6mm thick, eco-friendly"),
            ("Water Bottle", 899, 150, "32oz, stainless steel, leak-proof"),
            ("Resistance Bands Set", 1299, 100, "5-pack, various resistance levels"),
            ("Jump Rope", 599, 120, "Adjustable length, weighted handles"),
            ("Foam Roller", 1499, 60, "High-density foam, 18 inches"),
        ],
        "Beauty & Personal Care": [
            ("Dyson Supersonic Hair Dryer", 37900, 20, "Intelligent heat control, attachments"),
            ("La Mer Moisturizing Cream", 15900, 25, "1 oz, miracle broth, luxury skincare"),
            ("SK-II Facial Treatment Essence", 15900, 22, "Pitera essence, 7.7 oz"),
            ("Charlotte Tilbury Pillow Talk Set", 6500, 40, "Lipstick + lip liner, iconic nude pink"),
            ("Tom Ford Perfume Oud Wood", 24900, 15, "1.7 oz EDP, exotic oud fragrance"),
            ("Chanel No. 5", 11500, 30, "3.4 oz EDP, timeless classic"),
            ("Dior Sauvage", 9900, 35, "3.4 oz EDT, fresh and bold"),
            ("Olaplex Hair Repair Set", 8900, 45, "No. 3, 4, 5, 6, 7 complete system"),
            ("Sunday Riley Good Genes", 7500, 30, "Lactic acid treatment, 1.7 oz"),
            ("Tatcha Dewy Skin Cream", 5900, 38, "1.7 oz, Japanese skincare"),
            ("Toothbrush", 399, 200, "Soft bristles, ergonomic handle"),
            ("Shampoo", 599, 150, "16oz, sulfate-free, nourishing formula"),
            ("Body Wash", 499, 180, "16oz, moisturizing, refreshing scent"),
            ("Lip Balm", 299, 250, "SPF 15, moisturizing, multiple flavors"),
            ("Face Cleanser", 699, 120, "8oz, gentle formula, all skin types"),
        ],
    }
    
    products_data = []
    for category, items in categories_products.items():
        for name, price, stock, desc in items:
            products_data.append((name, category, price, stock, desc))
    
    cursor.executemany(
        "INSERT INTO products (name, category, price_cents, stock_qty, description) VALUES (?, ?, ?, ?, ?)",
        products_data
    )
    
    conn.commit()
    conn.close()
    print(f"✓ Seeded {len(customers_data)} customers and {len(products_data)} products")


def init_and_seed():
    """Initialize database and seed if needed."""
    init_db()
    seed_db()
