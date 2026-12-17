import json
from datetime import datetime, timedelta, timezone

import pandas as pd
from sqlalchemy import select

from app.db.models import Merchant, Transaction
from app.db.session import SessionLocal

DORMANT_DAYS = 21


def load_transactions(session) -> pd.DataFrame:
    """Load every transaction, joined with its merchant, into a DataFrame."""
    rows = session.execute(
        select(
            Transaction.id,
            Transaction.merchant_id,
            Transaction.amount_minor,
            Transaction.status,
            Transaction.created_at,
            Merchant.name.label("merchant_name"),
            Merchant.category,
            Merchant.region,
        )
        .select_from(Transaction)
        .join(Merchant, Merchant.id == Transaction.merchant_id)
    ).all()

    df = pd.DataFrame([row._asdict() for row in rows])

    # SQLite returns naive datetimes. The seed stored UTC, so treat them as UTC.
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)

    # Convert paise to rupees for reporting. Storage stays in paise.
    df["amount_inr"] = df["amount_minor"] / 100
    return df


def _revenue(df: pd.DataFrame) -> float:
    """Sum of successful transactions only. Failed and refunded don't count."""
    return round(df.loc[df["status"] == "success", "amount_inr"].sum(), 2)


def _growth_pct(current: float, previous: float) -> float | None:
    """Percent change. Returns None when the previous value is zero,
    because growth from zero is undefined and inventing a number would mislead."""
    if previous == 0:
        return None
    return round((current - previous) / previous * 100, 1)


def compute_weekly_kpis(df: pd.DataFrame, as_of: datetime | None = None) -> dict:
    """Calculate weekly KPIs. Pass as_of to get the same report every time."""
    as_of = as_of or datetime.now(timezone.utc)
    week_start = as_of - timedelta(days=7)
    prev_week_start = as_of - timedelta(days=14)
    dormant_cutoff = as_of - timedelta(days=DORMANT_DAYS)

    this_week = df[(df["created_at"] >= week_start) & (df["created_at"] < as_of)]
    last_week = df[(df["created_at"] >= prev_week_start) & (df["created_at"] < week_start)]

    this_rev = _revenue(this_week)
    last_rev = _revenue(last_week)

    success_rate = (
        round((this_week["status"] == "success").mean() * 100, 1)
        if len(this_week) else 0.0
    )

    # Top 5 merchants by successful revenue this week
    successful = this_week[this_week["status"] == "success"]
    top = successful.groupby("merchant_name")["amount_inr"].sum().nlargest(5).round(2)
    top_merchants = [{"name": name, "revenue_inr": value} for name, value in top.items()]

    # Dormant = no successful transaction in the last DORMANT_DAYS days
    last_success = df[df["status"] == "success"].groupby("merchant_id")["created_at"].max()
    dormant_ids = last_success[last_success < dormant_cutoff].index.tolist()

    return {
        "period_end": as_of.date().isoformat(),
        "transactions_this_week": int(len(this_week)),
        "revenue_inr_this_week": this_rev,
        "revenue_inr_last_week": last_rev,
        "revenue_growth_pct": _growth_pct(this_rev, last_rev),
        "success_rate_pct": success_rate,
        "top_merchants": top_merchants,
        "dormant_merchant_count": len(dormant_ids),
    }


if __name__ == "__main__":
    with SessionLocal() as session:
        df = load_transactions(session)

    kpis = compute_weekly_kpis(df)
    print(json.dumps(kpis, indent=2))