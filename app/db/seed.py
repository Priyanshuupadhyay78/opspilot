import random
from datetime import datetime, timedelta, timezone

from faker import Faker

from app.db import models as m
from app.db.base import Base
from app.db.session import SessionLocal, engine

SEED = 42
random.seed(SEED)
fake = Faker("en_IN")
Faker.seed(SEED)

CATEGORIES = ["grocery", "electronics", "fashion", "food", "services", "pharmacy"]
REGIONS = ["North", "South", "East", "West"]
TIERS = ["basic", "growth", "enterprise"]
ACCOUNT_MANAGERS = ["Priya Sharma", "Rahul Verma", "Anita Desai"]
ACTIVITY_TYPES = ["call", "email", "meeting", "note"]
NOTES = [
    "Discussed settlement timelines.",
    "Merchant asked about refund policy.",
    "Shared adoption tips for QR payments.",
    "Follow-up scheduled for next week.",
]


def make_merchants(session, n: int = 60) -> list[m.Merchant]:
    merchants = [
        m.Merchant(
            name=fake.company(),
            email=fake.unique.company_email(),
            category=random.choice(CATEGORIES),
            region=random.choice(REGIONS),
            tier=random.choices(TIERS, weights=[6, 3, 1])[0],
            account_manager=random.choice(ACCOUNT_MANAGERS),
            onboarded_at=fake.date_time_between(
                start_date="-2y", end_date="-30d", tzinfo=timezone.utc
            ),
        )
        for _ in range(n)
    ]
    session.add_all(merchants)
    session.flush()  # assigns database IDs without committing yet
    return merchants


def make_transactions(session, merchants, now: datetime) -> set[int]:
    # About 1 in 5 merchants goes quiet: no transactions in the last 21 days.
    dormant_ids = set(random.sample([x.id for x in merchants], k=12))

    rows = []
    for mer in merchants:
        latest = now - timedelta(days=21) if mer.id in dormant_ids else now
        for _ in range(random.randint(20, 120)):
            created = fake.date_time_between(
                start_date=now - timedelta(days=90),
                end_date=latest,
                tzinfo=timezone.utc,
            )
            rows.append(
                m.Transaction(
                    merchant_id=mer.id,
                    amount_minor=random.randint(5_000, 500_000),  # Rs 50 to Rs 5,000
                    status=random.choices(
                        ["success", "failed", "refunded"], weights=[90, 7, 3]
                    )[0],
                    created_at=created,
                )
            )
    session.add_all(rows)
    return dormant_ids


def make_activities(session, merchants, now: datetime) -> None:
    rows = []
    for mer in merchants:
        for _ in range(random.randint(0, 5)):
            rows.append(
                m.MerchantActivity(
                    merchant_id=mer.id,
                    activity_type=random.choice(ACTIVITY_TYPES),
                    note=random.choice(NOTES),
                    created_at=fake.date_time_between(
                        start_date=now - timedelta(days=120),
                        end_date=now,
                        tzinfo=timezone.utc,
                    ),
                )
            )
    session.add_all(rows)


def main() -> None:
    # Dev only: wipe and rebuild so the seed is repeatable.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    now = datetime.now(timezone.utc)
    with SessionLocal() as session:
        merchants = make_merchants(session)
        dormant = make_transactions(session, merchants, now)
        make_activities(session, merchants, now)
        session.commit()

    print(
        f"Seeded {len(merchants)} merchants, {len(dormant)} dormant (no tx in 21 days)."
    )


if __name__ == "__main__":
    main()
