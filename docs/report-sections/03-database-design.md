
# 3. Database Design

De database is relationeel opgezet rond users, clubs, members, ladders, teams en matches. De SQLAlchemy models staan in `backend/db.py`.

## Kernmodel

| Tabel | Doel |
| --- | --- |
| `users` | Account, profiel, wachtwoordhash, globale admin flag en calendar token. |
| `club` | Club waarvoor ladders georganiseerd worden. |
| `member` | User binnen een club, inclusief club-admin flag en ELO. |
| `sport` | Sportconfiguratie met `team_size`. |
| `ladder` | Competitie binnen een club voor een sport. |
| `team` | Team binnen een ladder. |
| `team_member` | Koppelt members aan teams. |
| `match` | Ladder match tussen twee teams. |
| `score` | Setscores per ladder match. |

## Ondersteunende Tabellen

| Tabel | Doel |
| --- | --- |
| `availability` | Beschikbare dagen per user. |
| `availability_slot` | Beschikbare tijdslots per user. |
| `password_reset_token` | Tijdelijke reset tokens. |
| `club_request` | Aanvragen voor nieuwe clubs. |
| `join_request` | Aanvragen om lid te worden van een club. |
| `team_event` | Notificaties rond teams en matches. |
| `friendly_match` | Niet-ladder match. |
| `friendly_match_player` | Spelers, response status en notificatie-dismiss status per friendly match. |
| `friendly_match_set` | Setscores voor friendly matches. |
| `match_reminder` | Reminders per match en user. |

## ERD

![matchup_erd.png](../screenshots/erd.png)
of 
https://dbdiagram.io/d/PPDB-6a0a1cbf697f99c16795be57

## Belangrijke Constraints

| Constraint | Waarom |
| --- | --- |
| `users.email` uniek | Een e-mailadres mag maar een account hebben. |
| `uq_user_club_membership` | Een user mag maar een keer lid zijn van dezelfde club. |
| `uq_team_member` | Een member mag maar een keer in hetzelfde team zitten. |
| `end_date >= start_date` | Ladderdatums moeten logisch zijn. |
| `home_team_id != away_team_id` | Een team kan niet tegen zichzelf spelen. |
| Match status check | Alleen `pending`, `confirmed`, `completed`, `cancelled`. |
| Score check | Scores mogen niet negatief zijn. |
| `end_time > start_time` | Availability slots moeten een geldige duur hebben. |

## Database Keuze

PostgreSQL past bij dit project omdat de app veel relaties en constraints heeft. De database is niet alleen opslag, maar bewaakt ook dat belangrijke regels niet door de applicatie kunnen worden gebroken.
