import pymysql
from pymysql.cursors import DictCursor
from domain.models import (
    User,
    Product,
    Sale,
    SaleItem,
    SupplierOrder,
    SupplierOrderItem,
    StockAlert,
)


class MySQLConnectionFactory:
    def __init__(self, host: str, port: int, user: str, password: str, database: str):
        self.params = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": False,
        }

    def connect(self):
        return pymysql.connect(**self.params)


class MySQLUserRepository:
    def __init__(self, db: MySQLConnectionFactory):
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            row = cur.fetchone()
            return self._map(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            row = cur.fetchone()
            return self._map(row) if row else None

    def list_by_role(self, role: str) -> list[User]:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE role = %s ORDER BY id", (role,))
            return [self._map(r) for r in cur.fetchall()]

    def create(self, user: User) -> User:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (full_name, email, password_hash, role, is_active) VALUES (%s,%s,%s,%s,%s)",
                (user.full_name, user.email, user.password_hash, user.role, user.is_active),
            )
            user.id = cur.lastrowid
            conn.commit()
            return user
    def update(self, user: User) -> User:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET full_name = %s, email = %s, password_hash = %s,
                    is_active = %s
                WHERE id = %s AND role = 'SUPPLIER'
                """,
                (user.full_name, user.email, user.password_hash,
                 user.is_active, user.id),
            )
            if cur.rowcount == 0:
                raise KeyError("Tedarikçi bulunamadı")
            conn.commit()
            return self.get_by_id(user.id)

    def deactivate(self, user_id: int) -> None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET is_active = FALSE WHERE id = %s AND role = 'SUPPLIER'",
                (user_id,),
            )
            if cur.rowcount == 0:
                raise KeyError("Tedarikçi bulunamadı")
            conn.commit()
    @staticmethod
    def _map(row: dict) -> User:
        return User(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            is_active=bool(row["is_active"]),
        )
