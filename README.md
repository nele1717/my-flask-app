Free Fire Squad Hub - Final Build
Features:
- Embedded team logo
- Dashboard (this week's totals) - auto-archives last week on first load
- Routine page (edit WEEKLY_ROUTINE inside app.py)
- Daily Updates (players upload screenshots + stats)
- Scrims & Earnings (viewable by all, add entries only with Admin PIN = 1717)
- Archive page (simple table of past weeks)
- Mobile-first responsive design

Run:
python -m venv .venv
source .venv/bin/activate   # or Windows .venv\Scripts\activate
pip install -r requirements.txt
python app.py
Open http://127.0.0.1:5000

Admin PIN in app.py: 1717
