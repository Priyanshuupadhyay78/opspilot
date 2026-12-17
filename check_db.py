from sqlalchemy import func, select

from app.db.models import Merchant, Transaction
from app.db.session import SessionLocal


def main() -> None:
    with SessionLocal() as session:
        merchant_count = session.scalar(select(func.count()).select_from(Merchant))
        transaction_count = session.scalar(select(func.count()).select_from(Transaction))

    print(f"merchants: {merchant_count}")
    print(f"transactions: {transaction_count}")


if __name__ == "__main__":
    main()