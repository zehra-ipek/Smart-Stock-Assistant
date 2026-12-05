from werkzeug.security import generate_password_hash, check_password_hash
from domain.models import User
from repositories.interfaces import UserRepository


class AuthService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    def register_user(self, full_name: str, email: str, password: str, role: str) -> User:
        role = role.upper().strip()
        if role not in {"OWNER", "CASHIER", "SUPPLIER"}:
            raise ValueError("Geçersiz rol. OWNER, CASHIER veya SUPPLIER olmalıdır.")
        if not full_name.strip() or not email.strip() or len(password) < 4:
            raise ValueError("Ad soyad, e-posta ve en az 4 karakterli şifre zorunludur.")
        if self.user_repo.get_by_email(email.strip()):
            raise ValueError("Bu e-posta adresi zaten kayıtlı.")

        user = User(
            id=None,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password_hash=generate_password_hash(password),
            role=role,
        )
        return self.user_repo.create(user)

    def authenticate(self, email: str, password: str) -> User:
        user = self.user_repo.get_by_email(email.strip())
        if not user or not user.is_active or not check_password_hash(user.password_hash, password):
            raise PermissionError("E-posta veya şifre hatalı.")
        return user
