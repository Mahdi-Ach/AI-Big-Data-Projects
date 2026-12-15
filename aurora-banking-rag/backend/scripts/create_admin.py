from getpass import getpass

from email_validator import validate_email
from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.bank import Bank
from app.models.enums import UserRole
from app.models.user import User


def main() -> None:
    db = SessionLocal()

    try:
        bank = db.scalar(select(Bank).where(Bank.code == "AURORE"))

        if bank is None:
            raise RuntimeError("Bank AURORE not found.")

        email = validate_email(
            input("Admin email: ").strip(),
            check_deliverability=False,
        ).normalized.lower()

        existing_user = db.scalar(
            select(User).where(User.email == email)
        )
        if existing_user is not None:
            raise ValueError("This email is already registered.")

        full_name = input("Full name: ").strip()
        if not full_name:
            raise ValueError("Full name cannot be empty.")

        password = getpass("Password (minimum 12 characters): ")
        confirmation = getpass("Confirm password: ")

        if len(password) < 12:
            raise ValueError("Password must contain at least 12 characters.")

        if password != confirmation:
            raise ValueError("Passwords do not match.")

        admin = User(
            bank_id=bank.id,
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
        )

        db.add(admin)
        db.commit()

        print(f"Administrator created successfully: {admin.email}")
        print(f"Bank: {bank.name} ({bank.code})")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
