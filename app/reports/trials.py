from app.db.session import SessionLocal
from app.reports.metrics import compute_weekly_kpis, load_transactions
from app.reports.summary import generate_summary

RUNS = 10


def main() -> None:
    with SessionLocal() as session:
        df = load_transactions(session)

    # One fixed KPI set for every trial, so the only variable is the LLM output.
    kpis = compute_weekly_kpis(df)

    passed = first_try = 0
    for i in range(1, RUNS + 1):
        result = generate_summary(kpis)
        passed += result.passed_check
        first_try += result.passed_check and result.attempts == 1
        print(
            f"run {i:2d}: passed={result.passed_check} "
            f"attempts={result.attempts} violations={result.violations}"
        )

    print()
    print(f"{passed}/{RUNS} passed the checks")
    print(f"{first_try}/{RUNS} passed on the first attempt")


if __name__ == "__main__":
    main()