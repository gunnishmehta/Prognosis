import os
import random
import datetime as dt

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
random.seed(42)
engine = create_engine(os.environ["ADMIN_DATABASE_URL"])

STATES = ["CA", "TX", "NY", "FL", "IL", "PA", "OH", "GA"]
SPECIALTIES = ["cardiology", "orthopedics", "primary_care", "oncology",
               "pediatrics", "dermatology", "neurology"]
ENC_TYPES = ["inpatient", "outpatient", "emergency", "telehealth"]
STATUSES = ["paid", "denied", "pending"]


def daterange(start: dt.date, end: dt.date) -> dt.date:
    delta = (end - start).days
    return start + dt.timedelta(days=random.randint(0, delta))


def main() -> None:
    with engine.begin() as c:
        providers = [
            (pid, random.choice(SPECIALTIES), random.choice(STATES), random.randint(1, 30))
            for pid in range(1, 51)
        ]
        c.execute(
            text("INSERT INTO providers VALUES (:a,:b,:c,:d)"),
            [dict(a=a, b=b, c=cc, d=d) for a, b, cc, d in providers],
        )

        patients = [
            (pid, random.randint(1940, 2018), random.choice(["F", "M", "O"]), random.choice(STATES))
            for pid in range(1, 2001)
        ]
        c.execute(
            text("INSERT INTO patients VALUES (:a,:b,:c,:d)"),
            [dict(a=a, b=b, c=cc, d=d) for a, b, cc, d in patients],
        )

        start, end = dt.date(2022, 1, 1), dt.date(2024, 12, 31)
        enc_rows, claim_rows = [], []
        claim_id = 1
        for eid in range(1, 8001):
            pat = random.randint(1, 2000)
            prov = random.randint(1, 50)
            edate = daterange(start, end)
            etype = random.choice(ENC_TYPES)
            dgroup = random.choice(SPECIALTIES)
            enc_rows.append((eid, pat, prov, edate, etype, dgroup))
            for _ in range(random.randint(1, 2)):
                amount = round(random.uniform(120, 9000), 2)
                status = random.choices(STATUSES, weights=[0.7, 0.2, 0.1])[0]
                paid = round(amount * random.uniform(0.5, 1.0), 2) if status == "paid" else 0.0
                claim_rows.append((claim_id, eid, edate, amount, paid, status))
                claim_id += 1

        c.execute(
            text("INSERT INTO encounters VALUES (:a,:b,:c,:d,:e,:f)"),
            [dict(a=a, b=b, c=cc, d=d, e=e, f=f) for a, b, cc, d, e, f in enc_rows],
        )
        c.execute(
            text("INSERT INTO claims VALUES (:a,:b,:c,:d,:e,:f)"),
            [dict(a=a, b=b, c=cc, d=d, e=e, f=f) for a, b, cc, d, e, f in claim_rows],
        )

    print("Seed complete.")


if __name__ == "__main__":
    main()
