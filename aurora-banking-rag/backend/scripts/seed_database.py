from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.bank import Bank


def main() -> None:
    db = SessionLocal()

    try:
        bank = db.scalar(
            select(Bank).where(Bank.code == "AURORE")
        )

        if bank is not None:
            print(f"Bank already exists: {bank.name} ({bank.code})")
            return

        bank = Bank(
            name="Banque Aurore",
            code="AURORE",
        )

        db.add(bank)
        db.commit()
        db.refresh(bank)

        print(f"Bank created successfully: {bank.name} ({bank.code})")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
