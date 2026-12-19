# AI-USAGE

## Tools used
- ChatGPT (OpenAI): helped translate the assessment brief into user stories, propose the prototype architecture, draft the Streamlit application, identify data-quality checks, and prepare this documentation.
- No AI model is called by the running application. There is no AI-generated decision or recommendation at runtime.

## What AI helped produce
- Streamlit page structure and dashboard components.
- Pandas data loading and normalization.
- Billing activity summaries and outlet prioritization logic.
- Outlet-type checklist draft.
- SQLite visit capture and documentation.

## Specific AI error caught
An early analysis treated the number of monthly billing rows as if it were necessarily the number of unique outlets billed. Those are different measures: multiple rows can exist for an outlet/month in some datasets, so the correct active-outlet measure is the distinct count of `Outlet Code` for the selected month. The implementation uses `nunique()` for billed-outlet counts and labels the monthly chart as billing value, avoiding the row-count interpretation.

## Human verification performed
- Inspected the actual CSV headers and sample records.
- Used distinct outlet-code counts for monthly billing activity.
- Kept source CSVs read-only and used SQLite for new visit records.
- Added explicit warnings where the source data does not support a production claim (BDM assignment, verified GPS, authentication, and historical order/collection data).

## Remaining verification
The prototype should be tested with the business owner and representative BDMs. Checklist wording, territory assignment, location tolerance and order/collection capture rules are assumptions, not confirmed policy.
