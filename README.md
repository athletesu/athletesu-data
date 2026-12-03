# athletesu-data

Public data behind AthletesU lead magnets.

- `portal/` – Empty Chair Tracker (athletes-university.com/portal-tracker-access).
  A GitHub Action pulls the transfer portal from CollegeFootballData.com every 6 hours,
  rebuilds `portal/data.json` + `portal/tracker.html`, and commits them. The GHL page is a
  small loader that pulls `tracker.html` from this repo, so nothing needs republishing in GHL.
- Needs one repo secret: `CFBD_KEY` (Settings → Secrets and variables → Actions).
