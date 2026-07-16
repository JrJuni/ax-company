# silent-failure

## Purpose

Find work that did not run or stopped midway without an agent recording a failure.

## Checks

- A matching success or failure completion record for every cron-wrapper start
- Missing scheduled runs and abnormally long execution
- Result logs without artifacts, or artifacts without result logs
- Repeated empty outputs or successful runs with no state change

When silent failure is suspected, report the task ID, time range, expected record, and actual record together.
