# Outlet360 — BDM Field Operations Prototype

A runnable Streamlit prototype for the Forward Deployed Engineer build task. It uses the four supplied CSV files and adds a local SQLite store for newly recorded visits.

## Requirements
- Python 3.10 or newer
- Internet connection for the first dependency installation

## Run locally (Windows)
1. Extract the project ZIP.
2. Open the extracted `outlet360` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

5. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

6. Start the application:

```bash
python -m streamlit run app.py
```

7. Open the local URL printed in the terminal (normally http://localhost:8501).

## Data files
Keep these four files inside the `data` folder; do not rename them:
- `outlets.csv`
- `billing-monthly.csv`
- `visit-log.csv`
- `bdms.csv`

The app reads them at startup. The original CSVs are not edited. New visit submissions are saved to `outlet360.db` in the project root.

## Features
- Management overview with monthly billing trend and outlet billing coverage
- BDM field desk with BDM selector and suggested outlet priorities
- Outlet explorer with search and filters, billing profile and historical visits
- Visit capture with outlet-type checklist, duration, purpose, order and collection amounts, remarks and optional coordinates
- Combined visit-history view and CSV export
- Data-quality view and explicit prototype limitations

## Important assumptions and limitations
- The supplied data contains BDM territories but no explicit BDM-to-outlet assignment table. The prototype matches outlet town to BDM territory where names match; if no match exists it shows all outlets. This is only a demo assumption and must be confirmed with the business.
- BDM selector is not authentication. There are no user accounts, permissions or secure sessions.
- Location coordinates are manually entered. Distance from the outlet master coordinates is displayed as a sanity check only; it is not verified GPS proof and can be spoofed.
- The historical visit log has no checklist answers, order values or collection amounts. Those are captured only for new app entries.
- No integration exists with ERP, billing, inventory, payment, Apple systems or messaging.
- No offline sync, production hosting, backups, audit-grade tamper resistance or privacy/security review is implemented.
- Inactivity is estimated from the last billing month in the supplied extract; it is not a live account status.
- This is an eight-hour assessment prototype, not a production-ready field force management system.

## Suggested next steps
1. Confirm territory and outlet assignment rules with the business.
2. Agree outlet-type checklist wording and required evidence with BDMs.
3. Implement secure BDM and manager authentication with role-based access.
4. Capture device GPS using a secure mobile/web permission flow and server-side distance validation.
5. Add offline-first visit capture and sync conflict handling.
6. Integrate live billing, stock, orders, collections and credit exposure from source systems.
7. Add beat planning, route optimization, alerts, audit logs and manager coaching views.
8. Deploy with managed database, backups, monitoring and access controls.

## Reset local test data
Stop Streamlit and delete `outlet360.db` to clear newly captured prototype visits. The four CSV source files remain unchanged.
