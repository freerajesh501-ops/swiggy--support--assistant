# Results

`python -m swiggy_assistant.evaluate` writes three files here:

- `latest_report.md`: the reliability report of the most recent run (committed to the repo)
- `report-<timestamp>.md`: the same report, kept per run
- `run-<timestamp>.json`: every message, reply, source, confidence, escalation and grade

Personal data is masked before anything is written.
