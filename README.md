# Student job-board applications analysis

## Files
- `analysis.py`: end-to-end reproducible analysis.
- `job-board-applications.csv`: original supplied input.
- `manager_note.md`: approximately 200-word decision note (slightly over 200 words to preserve caveats).
- `shortlist_rate_by_steps.png`: the requested chart.
- `outputs/`: generated cleaned data, metric CSVs, and Excel workbook.

## Re-run
Install Python 3 plus `pandas`, `numpy`, `matplotlib`, and `openpyxl`, then run:

```bash
python analysis.py job-board-applications.csv
```

The script recreates all files under `outputs/`. No external data or random sampling is used.

## Cleaning and method
- Six duplicate application IDs (each duplicated as an identical row) were deduplicated, retaining the first record: 1,206 rows become 1,200 unique applications.
- Fifteen blank `source` values were retained as `unknown`; they were not imputed.
- `work_mode` was trimmed and lowercased; `On-site`/`on-site` variants were standardized to `on_site`. Text categories and yes/no outcomes were trimmed and lowercased.
- Dates were parsed as dates. The supplied date range is 2026-07-01 through 2026-09-30.
- Paid means `stipend_inr_month > 0`; unpaid means exactly zero.
- Hiring yield = hires / applications * 100, including all applications in each source denominator.
- Shortlisting rates compare `steps_done == 4` with `steps_done < 4`.
- Reply-time averages/medians use only rows with a recorded `days_to_first_reply`. Missing reply days are counted as “no reply recorded”, not proof of never receiving a reply.

## Interpretation limits
The extract does not specify when it was taken. Missing reply times are therefore right-censored/pending as well as potentially unanswered. Source-by-role cells can be small; interpret their rates as directional, not definitive. The step-completion comparison is observational and does not establish causality.
