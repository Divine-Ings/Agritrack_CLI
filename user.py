
import hashlib


def hash_password(password):
    """Turn a password into text we can store in PostgreSQL."""
    text = password.strip().encode()
    return hashlib.sha256(text).hexdigest()


class User:
    """One staff member: admin or storekeeper."""

    def __init__(self, user_id, username, full_name, role, is_active=True):
        self.user_id = user_id
        self.username = username
        self.full_name = full_name
        self.role = role
        self.is_active = is_active

    def is_admin(self):
        return self.role == "admin"

    @staticmethod
    def login(db, username, password):
        """Return a User when the username and password match. Otherwise None."""
        sql = """
            SELECT u.user_id, u.username, u.full_name, u.password_hash, u.is_active, r.role_name
            FROM users AS u
            JOIN roles AS r ON r.role_id = u.role_id
            WHERE u.username = %s
        """
        row = db.query_one(sql, (username.strip().lower(),))
        if row is None:
            print("No account uses that username.")
            return None
        if row[3] != hash_password(password):
            print("Wrong password.")
            return None
        if row[4] is not True:
            print("This account is deactivated. Ask an admin to turn it back on.")
            return None
        return User(row[0], row[1], row[2], row[5], True)

    @staticmethod
    def get_all(db):
        sql = """
            SELECT u.user_id, u.username, u.full_name, r.role_name, u.is_active
            FROM users AS u
            JOIN roles AS r ON r.role_id = u.role_id
            ORDER BY r.role_name, u.username
        """
        rows = db.query(sql)
        users = []
        for row in rows:
            users.append(User(row[0], row[1], row[2], row[3], row[4]))
        return users

    @staticmethod
    def get_by_id(db, user_id):
        sql = """
            SELECT u.user_id, u.username, u.full_name, r.role_name, u.is_active
            FROM users AS u
            JOIN roles AS r ON r.role_id = u.role_id
            WHERE u.user_id = %s
        """
        row = db.query_one(sql, (user_id,))
        if row is None:
            return None
        return User(row[0], row[1], row[2], row[3], row[4])

    def save_new(self, db, password):
        """Insert a new staff account. Caller must already check the admin role."""
        if len(password.strip()) < 6:
            print("Password must be at least 6 characters.")
            return False
        if self.role not in ["admin", "storekeeper"]:
            print("Role must be admin or storekeeper.")
            return False
        row = db.execute_return(
            """
            INSERT INTO users (username, password_hash, full_name, role_id)
            SELECT %s, %s, %s, role_id FROM roles WHERE role_name = %s
            RETURNING user_id
            """,
            (self.username.strip().lower(), hash_password(password), self.full_name, self.role),
        )
        if row is None:
            print("That role does not exist.")
            return False
        self.user_id = row[0]
        return True

    def change_name(self, db, full_name):
        self.full_name = full_name
        db.execute(
            "UPDATE users SET full_name = %s WHERE user_id = %s",
            (self.full_name, self.user_id),
        )

    def change_password(self, db, password):
        if len(password.strip()) < 6:
            print("Password must be at least 6 characters.")
            return False
        db.execute(
            "UPDATE users SET password_hash = %s WHERE user_id = %s",
            (hash_password(password), self.user_id),
        )
        return True

    def set_active(self, db, is_active, actor):
        if actor.user_id == self.user_id and is_active is False:
            print("You cannot deactivate your own account while you are signed in.")
            return False
        self.is_active = is_active
        db.execute(
            "UPDATE users SET is_active = %s WHERE user_id = %s",
            (self.is_active, self.user_id),
        )
        return True
