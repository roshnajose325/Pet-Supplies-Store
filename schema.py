"""
SQL schema initialization and rich seed data for Paws & Clover pet store.
Works cleanly on both SQLite and PostgreSQL.
"""

from datetime import datetime, timezone
from werkzeug.security import generate_password_hash
from api.db import DBConnection, IS_POSTGRES


def _pk() -> str:
    return "SERIAL PRIMARY KEY" if IS_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


SEED_PRODUCTS = [
    {
        "slug": "meadow-feast-kibble",
        "name": "Meadow Feast Artisan Dog Kibble",
        "category": "Food & Treats",
        "pet_type": "Dog",
        "price": 1499.0,
        "compare_price": 1799.0,
        "stock": 28,
        "image_url": "/static/images/prod-treats.jpg",
        "badge": "Bestseller",
        "description": "Slow-baked grain-free nutrition crafted with wild salmon, sweet potato, oats, and omega-rich flaxseed for shiny coats and calm digestion.",
        "details": "2.5 kg resealable pouch · Vet-approved recipe · No artificial preservatives"
    },
    {
        "slug": "salmon-oat-heart-treats",
        "name": "Baked Salmon & Oat Heart Treats",
        "category": "Food & Treats",
        "pet_type": "Dog",
        "price": 549.0,
        "compare_price": 649.0,
        "stock": 42,
        "image_url": "/static/images/prod-treats.jpg",
        "badge": "Small Batch",
        "description": "Crunchy heart-shaped reward biscuits made with real Norwegian salmon, rolled oats, and a whisper of rosemary.",
        "details": "300 g glass-inspired refill pack · Suitable for dogs & curious cats"
    },
    {
        "slug": "saddle-leather-collar-set",
        "name": "Saddle Leather Collar & Leash Set",
        "category": "Accessories",
        "pet_type": "Dog",
        "price": 1899.0,
        "compare_price": 2299.0,
        "stock": 18,
        "image_url": "/static/images/prod-collar.jpg",
        "badge": "Handcrafted",
        "description": "Vegetable-tanned tan saddle leather collar with brushed solid brass hardware, paired with a soft braided cotton rope leash.",
        "details": "Adjustable M/L fit · Heavy-duty brass swivel clasp · Water-resistant wax finish"
    },
    {
        "slug": "nordic-birch-cat-tower",
        "name": "Nordic Birch & Bouclé Cat Tower",
        "category": "Beds & Gear",
        "pet_type": "Cat",
        "price": 4599.0,
        "compare_price": 5299.0,
        "stock": 9,
        "image_url": "/static/images/prod-cat-tree.jpg",
        "badge": "New Arrival",
        "description": "A sculptural two-tier cat lounge crafted from smooth birch plywood, tightly wound natural sisal posts, and cloud-soft cream bouclé cushions.",
        "details": "Height 82 cm · Removable washable covers · Scratch-post replacement compatible"
    },
    {
        "slug": "linen-travel-carrier-tote",
        "name": "Canvas & Leather Pet Travel Carrier",
        "category": "Beds & Gear",
        "pet_type": "Cat",
        "price": 2999.0,
        "compare_price": 3499.0,
        "stock": 14,
        "image_url": "/static/images/prod-carrier.jpg",
        "badge": "Cabin Ready",
        "description": "Structured breathable taupe canvas carrier tote trimmed in warm tan vegan leather, featuring dual mesh windows and an interior safety tether.",
        "details": "Supports pets up to 8 kg · Padded fleece base · Front zip pocket for treats & papers"
    },
    {
        "slug": "oatmeal-boucle-lounge-bed",
        "name": "Oatmeal Bouclé Orthopedic Lounge Bed",
        "category": "Beds & Gear",
        "pet_type": "Dog",
        "price": 3299.0,
        "compare_price": 3899.0,
        "stock": 11,
        "image_url": "/static/images/banner-grooming.jpg",
        "badge": "Staff Pick",
        "description": "Deep-bolster circular lounge bed with supportive memory-foam core wrapped in breathable oatmeal bouclé fabric for joint relief.",
        "details": "75 cm diameter · Non-slip base · Zip-off machine-washable outer cover"
    },
    {
        "slug": "chamomile-oat-spa-shampoo",
        "name": "Oat & Chamomile Botanical Spa Wash",
        "category": "Grooming",
        "pet_type": "Dog",
        "price": 749.0,
        "compare_price": 899.0,
        "stock": 35,
        "image_url": "/static/images/banner-grooming.jpg",
        "badge": "Gentle Care",
        "description": "pH-balanced tearless shampoo infused with colloidal oatmeal, chamomile blossom, and aloe vera to calm sensitive skin and leave fur pillowy soft.",
        "details": "400 ml amber pump bottle · Sulfate & paraben free · Safe for puppies & kittens"
    },
    {
        "slug": "braided-cotton-play-trio",
        "name": "Natural Cotton & Rope Enrichment Trio",
        "category": "Toys",
        "pet_type": "Dog",
        "price": 699.0,
        "compare_price": 849.0,
        "stock": 24,
        "image_url": "/static/images/prod-collar.jpg",
        "badge": "Eco Play",
        "description": "Durable undyed woven cotton tug rope, gentle chew ring, and crinkle fetch toy designed to keep jaws happy and teeth clean.",
        "details": "3-piece bundle · Biodegradable natural fibers · Ideal for medium & small breeds"
    },
    {
        "slug": "herb-seed-wellness-mix",
        "name": "Herbal Forage & Seed Wellness Blend",
        "category": "Food & Treats",
        "pet_type": "Small Pet",
        "price": 449.0,
        "compare_price": 529.0,
        "stock": 30,
        "image_url": "/static/images/prod-treats.jpg",
        "badge": "Organic",
        "description": "Nutrient-dense foraging blend of dried chamomile, dandelion leaf, timothy pellets, and millet for rabbits, guinea pigs, and songbirds.",
        "details": "450 g kraft pouch · Hand-sifted dust-free mix · Supports dental wear & enrichment"
    },
    {
        "slug": "calming-feather-perch-kit",
        "name": "Sisal Bell & Feather Play Kit",
        "category": "Toys",
        "pet_type": "Bird",
        "price": 599.0,
        "compare_price": 729.0,
        "stock": 6,
        "image_url": "/static/images/prod-cat-tree.jpg",
        "badge": "Low Stock",
        "description": "Hand-strung wooden beads, natural sisal tassel, and soft feather chime designed to spark curiosity for indoor birds and playful cats.",
        "details": "Food-safe mineral dye · Stainless clip hook · Encourages active foraging"
    }
]


def init_db() -> None:
    pk = _pk()
    with DBConnection() as db:
        db.execute(f"""
            CREATE TABLE IF NOT EXISTS users (
                id {pk},
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'customer',
                phone TEXT DEFAULT '',
                address TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS products (
                id {pk},
                slug TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                pet_type TEXT NOT NULL,
                price REAL NOT NULL,
                compare_price REAL,
                stock INTEGER NOT NULL DEFAULT 0,
                image_url TEXT NOT NULL,
                badge TEXT DEFAULT '',
                description TEXT NOT NULL,
                details TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS reviews (
                id {pk},
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                user_name TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS wishlist (
                id {pk},
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, product_id)
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS cart_items (
                id {pk},
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                quantity INTEGER NOT NULL DEFAULT 1,
                UNIQUE(user_id, product_id)
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS orders (
                id {pk},
                order_number TEXT NOT NULL UNIQUE,
                user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                shipping_address TEXT NOT NULL,
                city TEXT NOT NULL,
                postal_code TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                promo_code TEXT DEFAULT '',
                subtotal REAL NOT NULL,
                discount REAL NOT NULL DEFAULT 0,
                shipping REAL NOT NULL DEFAULT 0,
                total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS order_items (
                id {pk},
                order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
                product_name TEXT NOT NULL,
                unit_price REAL NOT NULL,
                quantity INTEGER NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS pets (
                id {pk},
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                species TEXT NOT NULL,
                breed TEXT DEFAULT '',
                age TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS appointments (
                id {pk},
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                pet_name TEXT NOT NULL,
                species TEXT NOT NULL,
                service_type TEXT NOT NULL,
                appointment_date TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Confirmed',
                created_at TEXT NOT NULL
            )
        """)

        db.execute(f"""
            CREATE TABLE IF NOT EXISTS newsletter (
                id {pk},
                email TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
        """)

        # Seed accounts if not present
        admin = db.fetchone("SELECT id FROM users WHERE email = ?", ("admin@pawsandclover.shop",))
        if not admin:
            db.execute(
                """INSERT INTO users (name, email, password_hash, role, phone, address, created_at)
                   VALUES (?, ?, ?, 'admin', ?, ?, ?)""",
                (
                    "Store Admin",
                    "admin@pawsandclover.shop",
                    generate_password_hash("Admin123!"),
                    "+91 98000 11223",
                    "Paws & Clover Studio, MG Road",
                    _now_iso(),
                ),
            )

        demo = db.fetchone("SELECT id FROM users WHERE email = ?", ("roshna@example.com",))
        if not demo:
            demo_id = db.insert_returning_id(
                """INSERT INTO users (name, email, password_hash, role, phone, address, created_at)
                   VALUES (?, ?, ?, 'customer', ?, ?, ?)""",
                (
                    "Roshna Anjili Jose",
                    "roshna@example.com",
                    generate_password_hash("Paws123!"),
                    "+91 98470 55667",
                    "14 Marine Drive, Kochi",
                    _now_iso(),
                ),
            )
            db.execute(
                """INSERT INTO pets (user_id, name, species, breed, age, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (demo_id, "Milo", "Dog", "Golden Retriever", "2 years", "Loves salmon treats and gentle brushing.", _now_iso()),
            )
        else:
            demo_id = demo["id"]

        # Seed products if table is empty
        count_row = db.fetchone("SELECT COUNT(*) AS cnt FROM products")
        if count_row and count_row["cnt"] == 0:
            product_ids = []
            for p in SEED_PRODUCTS:
                pid = db.insert_returning_id(
                    """INSERT INTO products
                       (slug, name, category, pet_type, price, compare_price, stock, image_url, badge, description, details, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        p["slug"],
                        p["name"],
                        p["category"],
                        p["pet_type"],
                        p["price"],
                        p["compare_price"],
                        p["stock"],
                        p["image_url"],
                        p["badge"],
                        p["description"],
                        p["details"],
                        _now_iso(),
                    ),
                )
                product_ids.append(pid)

            # Seed sample reviews
            sample_reviews = [
                (product_ids[1], demo_id, "Roshna Anjili Jose", 5, "Milo goes straight for these treats during training sessions — crisp and smells genuinely wholesome!"),
                (product_ids[2], None, "Ananya Menon", 5, "The saddle leather feels supple right out of the box and the brass clasp looks timeless."),
                (product_ids[3], None, "Karthik Nair", 4, "Super sturdy birch frame and our tabby claimed the top bouclé perch within five minutes."),
                (product_ids[4], None, "Meera Thomas", 5, "Breezy, stylish, and spacious enough for vet visits without looking like a plastic crate.")
            ]
            for pid, uid, uname, rating, comment in sample_reviews:
                db.execute(
                    """INSERT INTO reviews (product_id, user_id, user_name, rating, comment, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (pid, uid, uname, rating, comment, _now_iso()),
                )

            # Seed one delivered demo order for the sample customer
            order_id = db.insert_returning_id(
                """INSERT INTO orders
                   (order_number, user_id, customer_name, customer_email, shipping_address, city, postal_code,
                    payment_method, promo_code, subtotal, discount, shipping, total, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "PC-2026-1001",
                    demo_id,
                    "Roshna Anjili Jose",
                    "roshna@example.com",
                    "14 Marine Drive",
                    "Kochi",
                    "682011",
                    "Demo Card •••• 4242",
                    "PAWS10",
                    2448.0,
                    244.8,
                    0.0,
                    2203.2,
                    "Delivered",
                    _now_iso(),
                ),
            )
            db.execute(
                """INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                   VALUES (?, ?, ?, ?, ?)""",
                (order_id, product_ids[2], SEED_PRODUCTS[2]["name"], SEED_PRODUCTS[2]["price"], 1),
            )
            db.execute(
                """INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                   VALUES (?, ?, ?, ?, ?)""",
                (order_id, product_ids[1], SEED_PRODUCTS[1]["name"], SEED_PRODUCTS[1]["price"], 1),
            )
