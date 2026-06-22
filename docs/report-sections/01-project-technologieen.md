
# 1. Project En Technologieen

## Appbeschrijving

MatchUp is een webapplicatie voor tennis- en padelclubs die een doorlopende laddercompetitie willen organiseren. Spelers kunnen zich registreren, lid worden van een club, teams vormen, beschikbaarheid invullen, wedstrijden plannen en scores indienen.

Het verschil met een klassiek toernooi is dat de competitie continu loopt. Spelers blijven actief doordat ze via gewonnen wedstrijden stijgen in de ranking.

## Doel Van De App

De app lost drie praktische problemen op:

- Clubs hebben een centrale plek nodig voor leden, teams, ladders en wedstrijden.
- Spelers moeten eenvoudig matches kunnen plannen op basis van gedeelde beschikbaarheid.
- Rankings moeten automatisch worden bijgewerkt na bevestigde resultaten.

## Technologieen

| Laag | Technologieen |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, React Router |
| Backend | Python, Flask, Flask Blueprints, Flask-CORS |
| Database | PostgreSQL, SQLAlchemy ORM, psycopg 3 |
| Migraties | Flask-Migrate / Alembic |
| Authenticatie | JWT Bearer tokens, Werkzeug password hashing |
| Mail | Flask-Mail voor password reset en meldingen |
| Scheduling | APScheduler voor reminders |
| Testing | Pytest, Vitest, Playwright |
| Deployment | Gunicorn, Nginx, systemd |
| Hosting | Google Cloud Platform, `team5.ua-ppdb.com` |

## Belangrijke Bestanden

| Bestand/map | Doel |
| --- | --- |
| `backend/app.py` | Flask app factory, blueprint registratie en algemene API routes. |
| `backend/db.py` | SQLAlchemy models, constraints en matchresultaatverwerking. |
| `backend/routes/` | Auth, clubs, admin, matches, profile, calendar, reminders en friendly matches. |
| `backend/matchmaking.py` | Automatische matchvoorstellen op basis van availability en ELO-gap. |
| `backend/elo.py` | Eenvoudige ELO-berekening. |
| `frontend/src/App.tsx` | React routes. |
| `frontend/src/pages/` | Pagina's voor login, clubs, teams, matches, admin, profiel, enz. |
| `nginx/webapp` | Productie reverse proxy. |
| `service/webapp.service` | Gunicorn systemd service. |

## Screenshot

![Home page screenshot](../screenshots/home-page.png)

