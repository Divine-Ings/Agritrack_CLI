import getpass
import os

try:
    import psycopg2
except ImportError:
    print("Install the database library first: pip install -r requirements.txt")
    raise SystemExit(1)

from models.user import hash_password


def load_env():
    """Read .env from the project folder. Skip it if the file is missing."""
    # models/ is inside the project, so go one folder up to find .env
    folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(folder, ".env")
    if not os.path.exists(path):
        return
    file = open(path, "r", encoding="utf-8")
    for line in file:
        text = line.strip()
        if text == "" or text.startswith("#") or "=" not in text:
            continue
        key, value = text.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key not in os.environ:
            os.environ[key] = value
    file.close()


class Database:
    """Connects to PostgreSQL and runs SQL statements."""

    def __init__(self):
        self.connection = None

    def settings(self, dbname):
        load_env()
        settings = {
            "host": os.getenv("PGHOST", "localhost"),
            "port": int(os.getenv("PGPORT", "5432")),
            "dbname": dbname,
            "user": os.getenv("PGUSER", getpass.getuser()),
        }
        password = os.getenv("PGPASSWORD", "")
        if password != "":
            settings["password"] = password
        return settings

    def connect(self):
        """Open the agritrack database. Create it the first time."""
        try:
            self.connection = psycopg2.connect(**self.settings("agritrack"))
        except psycopg2.OperationalError as error:
            if "does not exist" not in str(error):
                print("Could not connect to PostgreSQL.")
                print(error)
                raise SystemExit(1)
            self.create_database()
            self.connection = psycopg2.connect(**self.settings("agritrack"))
        print("Connected to PostgreSQL database: agritrack")

    def create_database(self):
        admin = psycopg2.connect(**self.settings("postgres"))
        admin.autocommit = True
        cursor = admin.cursor()
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'agritrack'")
        if cursor.fetchone() is None:
            cursor.execute("CREATE DATABASE agritrack")
        cursor.close()
        admin.close()

    def execute(self, sql, values=None):
        """Run INSERT, UPDATE, or DELETE, then save it."""
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, values)
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        finally:
            cursor.close()

    def execute_return(self, sql, values=None):
        """Run INSERT ... RETURNING and give back the new row."""
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, values)
            row = cursor.fetchone()
            self.connection.commit()
            return row
        except Exception:
            self.connection.rollback()
            raise
        finally:
            cursor.close()

    def query(self, sql, values=None):
        """Run SELECT and give back every row."""
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, values)
            rows = cursor.fetchall()
            self.connection.commit()
            return rows
        except Exception:
            self.connection.rollback()
            raise
        finally:
            cursor.close()

    def query_one(self, sql, values=None):
        rows = self.query(sql, values)
        if len(rows) == 0:
            return None
        return rows[0]

    def create_tables(self):
        """Create the six tables if this is the first run."""
        statements = [
            """
            CREATE TABLE IF NOT EXISTS roles (
                role_id SERIAL PRIMARY KEY,
                role_name VARCHAR(30) NOT NULL UNIQUE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id SERIAL PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name VARCHAR(120) NOT NULL,
                role_id INTEGER NOT NULL REFERENCES roles (role_id),
                is_active BOOLEAN NOT NULL DEFAULT TRUE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS farmers (
                farmer_id SERIAL PRIMARY KEY,
                full_name VARCHAR(120) NOT NULL,
                phone_number VARCHAR(20) NOT NULL UNIQUE,
                village VARCHAR(80) NOT NULL,
                is_active BOOLEAN NOT NULL DEFAULT TRUE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS crop_prices (
                crop_name VARCHAR(60) PRIMARY KEY,
                base_cost_rwf NUMERIC(12, 2) NOT NULL CHECK (base_cost_rwf >= 0),
                updated_by INTEGER REFERENCES users (user_id) ON DELETE SET NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS crop_batches (
                batch_id SERIAL PRIMARY KEY,
                farmer_id INTEGER NOT NULL REFERENCES farmers (farmer_id),
                crop_name VARCHAR(60) NOT NULL REFERENCES crop_prices (crop_name),
                weight_kg NUMERIC(12, 2) NOT NULL CHECK (weight_kg > 0),
                storage_bin VARCHAR(30) NOT NULL,
                shelf_life_days INTEGER NOT NULL CHECK (shelf_life_days > 0),
                received_on DATE NOT NULL DEFAULT CURRENT_DATE,
                status VARCHAR(20) NOT NULL DEFAULT 'in_storage',
                recorded_by INTEGER REFERENCES users (user_id) ON DELETE SET NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS price_quotes (
                quote_id SERIAL PRIMARY KEY,
                batch_id INTEGER NOT NULL REFERENCES crop_batches (batch_id) ON DELETE CASCADE,
                base_cost_rwf NUMERIC(12, 2) NOT NULL,
                transport_cost_rwf NUMERIC(12, 2) NOT NULL,
                margin_percent NUMERIC(5, 2) NOT NULL,
                fair_price_per_kg NUMERIC(12, 2) NOT NULL,
                total_value_rwf NUMERIC(14, 2) NOT NULL,
                quoted_by INTEGER REFERENCES users (user_id) ON DELETE SET NULL
            )
            """,
        ]
        for sql in statements:
            self.execute(sql)

    def seed(self):
        """Add the demo logins, prices, and sample stock once."""
        self.execute(
            "INSERT INTO roles (role_name) VALUES (%s) ON CONFLICT (role_name) DO NOTHING",
            ("admin",),
        )
        self.execute(
            "INSERT INTO roles (role_name) VALUES (%s) ON CONFLICT (role_name) DO NOTHING",
            ("storekeeper",),
        )
        self.ensure_user("admin", "Admin#2026", "Keza Admin", "admin")
        self.ensure_user("clerk", "Clerk#2026", "Jean Pierre Clerk", "storekeeper")

        prices = [("Maize", 250), ("Beans", 400), ("Rice", 380)]
        admin = self.query_one("SELECT user_id FROM users WHERE username = %s", ("admin",))
        for crop_name, base_cost in prices:
            self.execute(
                """
                INSERT INTO crop_prices (crop_name, base_cost_rwf, updated_by)
                VALUES (%s, %s, %s)
                ON CONFLICT (crop_name) DO NOTHING
                """,
                (crop_name, base_cost, admin[0]),
            )

        count = self.query_one("SELECT COUNT(*) FROM farmers")
        if count[0] > 0:
            return

        farmers = [
            ("Jean Bosco", "+250788100001", "Nyamata"),
            ("Aline Uwase", "+250788100002", "Musanze"),
            ("Eric Habimana", "+250788100003", "Huye"),
        ]
        farmer_ids = {}
        for full_name, phone, village in farmers:
            row = self.execute_return(
                """
                INSERT INTO farmers (full_name, phone_number, village)
                VALUES (%s, %s, %s)
                RETURNING farmer_id
                """,
                (full_name, phone, village),
            )
            farmer_ids[phone] = row[0]

        clerk = self.query_one("SELECT user_id FROM users WHERE username = %s", ("clerk",))
        # phone, crop, kg, bin, shelf life, days ago
        samples = [
            ("+250788100001", "Maize", 500, "Bin-A1", 30, 28),
            ("+250788100003", "Rice", 350, "Bin-C1", 20, 25),
            ("+250788100001", "Maize", 120, "Bin-A2", 45, 10),
            ("+250788100002", "Beans", 200, "Bin-B2", 60, 0),
        ]
        for phone, crop_name, weight, storage_bin, shelf_life, days_ago in samples:
            self.execute(
                """
                INSERT INTO crop_batches (
                    farmer_id, crop_name, weight_kg, storage_bin,
                    shelf_life_days, received_on, recorded_by
                )
                VALUES (%s, %s, %s, %s, %s, CURRENT_DATE - %s, %s)
                """,
                (farmer_ids[phone], crop_name, weight, storage_bin, shelf_life, days_ago, clerk[0]),
            )

    def ensure_user(self, username, password, full_name, role_name):
        """Create a demo account, or reset its classroom password."""
        password_hash = hash_password(password)
        found = self.query_one("SELECT user_id FROM users WHERE username = %s", (username,))
        if found is None:
            self.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role_id)
                SELECT %s, %s, %s, role_id FROM roles WHERE role_name = %s
                """,
                (username, password_hash, full_name, role_name),
            )
        else:
            self.execute(
                "UPDATE users SET password_hash = %s, is_active = TRUE WHERE username = %s",
                (password_hash, username),
            )


if __name__ == "__main__":
    # Presentation morning: python -m models.database
    # This deletes the rows and loads the sample again, so the warning is 2 days.
    typed = input("Type RESET to delete AgriTrack data and load the sample again: ").strip()
    if typed != "RESET":
        print("Cancelled.")
    else:
        db = Database()
        db.connect()
        db.execute(
            "DROP TABLE IF EXISTS price_quotes, crop_batches, crop_prices, farmers, users, roles CASCADE"
        )
        db.create_tables()
        db.seed()
        print("Sample farmers, batches, and demo logins are loaded.")
