#!/usr/bin/env python3
"""Reproducible analysis of the July-September 2026 student job-board applications.

Run: python analysis.py job-board-applications.csv
Requires: pandas, numpy, matplotlib, openpyxl
Outputs are written to ./outputs/.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("job-board-applications.csv")
out = Path("outputs")
out.mkdir(exist_ok=True)

raw = pd.read_csv(input_path)
required = {
    "application_id", "applied_on", "role_category", "work_mode",
    "stipend_inr_month", "source", "steps_done", "shortlisted",
    "interviewed", "hired", "days_to_first_reply"
}
missing = required - set(raw.columns)
if missing:
    raise ValueError(f"Missing required columns: {sorted(missing)}")

# Exact duplicate application IDs are treated as duplicate records; keep first occurrence.
clean = raw.drop_duplicates(subset="application_id", keep="first").copy()
clean["applied_on"] = pd.to_datetime(clean["applied_on"], errors="coerce")
clean["work_mode"] = clean["work_mode"].astype("string").str.strip().str.lower()
clean["work_mode"] = clean["work_mode"].replace({"on-site": "on_site", "onsite": "on_site"})
clean["source"] = clean["source"].astype("string").str.strip().str.lower().fillna("unknown")
for col in ["role_category", "shortlisted", "interviewed", "hired"]:
    clean[col] = clean[col].astype("string").str.strip().str.lower()
clean["paid_status"] = np.where(clean["stipend_inr_month"] > 0, "Paid", "Unpaid")

source_summary = clean.groupby("source").agg(
    applications=("application_id", "size"),
    hires=("hired", lambda s: (s == "yes").sum())
).reset_index()
source_summary["hires_per_100_applications"] = (
    100 * source_summary["hires"] / source_summary["applications"]
).round(2)
source_summary = source_summary.sort_values(
    "hires_per_100_applications", ascending=False
)

role_source = clean.groupby(["role_category", "source"]).agg(
    applications=("application_id", "size"),
    hires=("hired", lambda s: (s == "yes").sum())
).reset_index()
role_source["hires_per_100_applications"] = (
    100 * role_source["hires"] / role_source["applications"]
).round(2)
role_winners = (
    role_source.sort_values(
        ["role_category", "hires_per_100_applications", "applications"],
        ascending=[True, False, False]
    ).groupby("role_category").head(1)
)

step_summary = clean.assign(
    step_group=np.where(clean["steps_done"].eq(4), "All 4 steps", "Fewer than 4")
).groupby("step_group").agg(
    applications=("application_id", "size"),
    shortlisted=("shortlisted", lambda s: (s == "yes").sum())
).reset_index()
step_summary["shortlist_rate_pct"] = (
    100 * step_summary["shortlisted"] / step_summary["applications"]
).round(2)

reply_summary = clean.groupby("paid_status").agg(
    applications=("application_id", "size"),
    replied=("days_to_first_reply", lambda s: s.notna().sum()),
    no_reply_recorded=("days_to_first_reply", lambda s: s.isna().sum()),
    mean_days_among_replied=("days_to_first_reply", "mean"),
    median_days_among_replied=("days_to_first_reply", "median")
).reset_index()
reply_summary["no_reply_recorded_pct"] = (
    100 * reply_summary["no_reply_recorded"] / reply_summary["applications"]
).round(2)
reply_summary[["mean_days_among_replied", "median_days_among_replied"]] = (
    reply_summary[["mean_days_among_replied", "median_days_among_replied"]].round(2)
)

clean.to_csv(out / "cleaned_applications.csv", index=False)
source_summary.to_csv(out / "source_hiring_yield.csv", index=False)
role_source.to_csv(out / "source_hiring_yield_by_role.csv", index=False)
role_winners.to_csv(out / "top_source_by_role.csv", index=False)
step_summary.to_csv(out / "shortlisting_by_steps.csv", index=False)
reply_summary.to_csv(out / "reply_speed_paid_vs_unpaid.csv", index=False)

# One decision-focused chart.
order = ["All 4 steps", "Fewer than 4"]
rates = step_summary.set_index("step_group").loc[order, "shortlist_rate_pct"]
fig, ax = plt.subplots(figsize=(8, 4.8))
bars = ax.bar(order, rates)
ax.set_ylabel("Shortlisted applications (%)")
ax.set_title("Shortlisting rate by application-step completion")
ax.set_ylim(0, max(rates) * 1.25)
for bar, value in zip(bars, rates):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
            f"{value:.1f}%", ha="center", va="bottom", fontweight="bold")
ax.text(0.5, -0.22,
        f"Absolute difference: {rates.iloc[0] - rates.iloc[1]:.1f} percentage points",
        transform=ax.transAxes, ha="center")
fig.tight_layout()
fig.savefig(out / "shortlist_rate_by_steps.png", dpi=180, bbox_inches="tight")
plt.close(fig)

with pd.ExcelWriter(out / "analysis_workbook.xlsx", engine="openpyxl") as writer:
    raw.to_excel(writer, sheet_name="Raw data", index=False)
    clean.to_excel(writer, sheet_name="Cleaned data", index=False)
    source_summary.to_excel(writer, sheet_name="Source yield", index=False)
    role_source.to_excel(writer, sheet_name="Yield by role", index=False)
    role_winners.to_excel(writer, sheet_name="Role leaders", index=False)
    step_summary.to_excel(writer, sheet_name="Steps and shortlist", index=False)
    reply_summary.to_excel(writer, sheet_name="Reply speed", index=False)

print(f"Input rows: {len(raw)} | unique application IDs: {len(clean)}")
print(f"Removed duplicate rows: {len(raw) - len(clean)}")
print(f"Outputs saved to: {out.resolve()}")
