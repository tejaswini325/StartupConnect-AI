"""Real-sample run of the domain-level email check over every startup in the dataset.

    cd backend && python -m scripts.domain_report            (prints a table, writes domain_report.csv)

Uses live DNS only (MX lookups). No mailbox is probed and no email is sent. Paste the table into the methodology doc.
"""
import csv

from app.data.startups import STARTUPS
from app.services.email_discovery import check_domain

rows = []
for s in STARTUPS:
    r = check_domain(s["website"])
    rows.append({"startup": s["name"], "record": s["verification"], "domain": r["domain"] or "-", "status": r["status"],
                 "provider": r["provider"] or "-", "mx": "; ".join(r["mx_hosts"][:2]) or "-"})

print("| Startup | Record | Domain | Mail | Provider |\n| --- | --- | --- | --- | --- |")
for r in rows:
    print(f"| {r['startup']} | {r['record']} | {r['domain']} | {r['status']} | {r['provider']} |")
ok = sum(r["status"] == "mx_found" for r in rows)
print(f"\n{ok}/{len(rows)} domains accept mail; "
      f"{sum(r['status'] == 'no_website' for r in rows)} have no website recorded; "
      f"{sum(r['status'] == 'unavailable' for r in rows)} lookups could not complete.")
with open("domain_report.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
