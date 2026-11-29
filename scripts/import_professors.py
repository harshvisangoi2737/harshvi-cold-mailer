# -*- coding: utf-8 -*-
"""Turn ../harshvi_professors.csv into data/professors.json (git-ignored), keeping the CSV order."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "harshvi_professors.csv"


def to_record(row: dict) -> dict:
    return {"id": row["ID"], "name": row["Name"], "title": row["Title"], "university": row["University"],
            "country": row["Country"], "timezone": row["Timezone"], "email": row["Email"],
            "confidence": row["Email Confidence"], "flags": row["Email Note"], "track": row["Pool"],
            "env_domain": row["Research Area"], "secondary": row["Secondary Areas"],
            "paper": row["Recent AI+Chem Paper"], "topics": row["Research Topics"], "tier": "A", "sendable": True}


def main() -> None:
    with open(SOURCE, encoding="utf-8-sig", newline="") as f:
        records = [to_record(row) for row in csv.DictReader(f)]
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "professors.json").write_text(json.dumps(records, indent=1, ensure_ascii=False))
    print(f"{len(records)} professors")


if __name__ == "__main__":
    main()
