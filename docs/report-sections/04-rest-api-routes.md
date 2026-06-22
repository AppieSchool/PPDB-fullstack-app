# 4. REST API Routes

De backend is een Flask API. De meeste `/api/...` routes gebruiken `Authorization: Bearer <token>`. Admin routes vereisen ook `admin_required`.

## Auth

| Methode | Route | Doel |
| --- | --- | --- |
| `POST` | `/api/auth/register` | User registreren. |
| `POST` | `/api/auth/login` | JWT-token krijgen. |
| `POST` | `/api/auth/forgot-password` | Resetlink aanvragen. |
| `POST` | `/api/auth/reset-password` | Wachtwoord resetten. |

## Profile

| Methode | Route | Doel |
| --- | --- | --- |
| `GET` | `/api/profile` | Ophalen |
| `PUT` | `/api/profile` | Aanpassen |
| `GET` | `/api/profile/club-status` | Clubstatus |
| `PUT` | `/api/profile/change-email` | Email wijzigen |
| `PUT` | `/api/profile/change-name` | Naam wijzigen |
| `PUT` | `/api/profile/change-birthday` | Geboortedatum wijzigen |
| `GET` | `/api/profile/stats` | Statistieken |

## Clubs En Ladders

### Club Management

- **GET** `/api/clubs` – Clubs tonen
- **GET** `/api/clubs/<id>/members` – Clubleden (admin)
- **POST** `/api/clubs/<id>/join-request` – Join request sturen
- **GET** `/api/clubs/<id>/join-requests` – Join requests bekijken
- **POST** `/api/clubs/join-requests/<id>/review` – Verzoek goedkeuren/weigeren
- **POST** `/api/clubs/request` – Nieuw club aanvragen
- **POST** `/api/clubs/<id>/leave` – Club verlaten
- **DELETE** `/api/clubs/<id>` – Club verwijderen

### Ladder Management

- **POST** `/api/clubs/<id>/ladders` – Ladder aanmaken
- **GET** `/api/clubs/<id>/ladders` – Ladders van de club
- **GET** `/api/ladders` – Mijn ladders tonen
- **POST** `/api/ladders/<id>/join` – Solo ladder joinen

## Teams

| Methode | Route | Doel |
| --- | --- | --- |
| `GET` | `/api/teams` | Tonen |
| `GET` | `/api/teams/my-teams` | Mijn teams |
| `POST` | `/api/teams` | Aanmaken |
| `POST` | `/api/teams/<id>/join` | Joinen |

## Availability

| Methode | Route | Doel |
| --- | --- | --- |
| `GET` | `/api/availability` | Ophalen |
| `POST` | `/api/availability` | Opslaan |

Opmerking: de weekmodus in de frontend gebruikt geen aparte recurrence endpoint. De frontend berekent de concrete datums en stuurt die als normale `slots` naar `POST /api/availability`.

## Matches

| Methode | Route | Doel |
| --- | --- | --- |
| `POST` | `/api/matches` | Aanmaken |
| `GET` | `/api/matches` | Tonen/filteren |
| `POST` | `/api/matches/<id>/confirm` | Bevestigen |
| `POST` | `/api/matches/<id>/decline` | Annuleren |
| `POST` | `/api/matches/<id>/result` | Score indienen |
| `POST` | `/api/matches/<id>/confirm-results` | Score bevestigen |
| `POST` | `/api/matches/<id>/decline-result` | Score weigeren |
| `POST` | `/api/matches/<id>/claim-scheduling` | Planning claimen |
| `GET` | `/api/matches/<id>/scheduling-info` | Overlap/contactinfo |
| `POST` | `/api/matches/<id>/schedule` | Plannen |
| `POST` | `/api/matches/matchmake/preview` | Preview matchmaking |
| `POST` | `/api/matches/matchmake` | Matches genereren |

## Friendly Matches

| Methode | Route | Doel |
| --- | --- | --- |
| `GET` | `/api/friendly-matches/sports` | Sports ophalen |
| `GET` | `/api/friendly-matches/candidates` | Kandidaten tonen |
| `POST` | `/api/friendly-matches` | Aanmaken |
| `GET` | `/api/friendly-matches/<id>` | Detail |
| `POST` | `/api/friendly-matches/<id>/accept` | Accepteren |
| `POST` | `/api/friendly-matches/<id>/reject` | Afwijzen |
| `POST` | `/api/friendly-matches/<id>/score` | Score invoeren |
| `GET` | `/api/users/<id>/friendly-history` | History |

## Calendar, Notifications En Reminders

| Methode | Route | Doel |
| --- | --- | --- |
| `GET` | `/api/calendar` | Events ophalen |
| `GET` | `/api/calendar.ics` | iCal download |
| `GET` | `/api/calendar/feed/<token>.ics` | iCal feed |
| `GET` | `/api/notifications` | Notificaties ophalen |
| `PATCH` | `/api/notifications/read` | Gelezen zetten |
| `DELETE` | `/api/notifications/<type>/<id>` | Notificatie verwijderen |
| `POST` | `/api/reminders` | Instellen |
| `GET` | `/api/reminders` | Ophalen |
| `DELETE` | `/api/reminders/<match_id>` | Verwijderen |

`GET /api/calendar` combineert availability dates, availability slots, ladder match events en friendly match events. De frontend gebruikt het `type` veld om match events als ladder match of friendly match te tonen.

`GET /api/notifications` combineert join requests, team events/team invites, match reminders en pending friendly match invites. `DELETE /api/notifications/<type>/<id>` verbergt een notificatie zonder de onderliggende aanvraag of friendly match te verwijderen.

## Admin

- **GET** `/api/admin/users` – Users beheren
- **DELETE** `/api/admin/users/<id>` – User verwijderen
- **GET** `/api/admin/users/<id>/details` – Userdetails
- **GET** `/api/admin/clubs` – Clubs tonen
- **GET** `/api/admin/teams` – Teams tonen
- **PUT** `/api/admin/users/<id>/club` – User club aanpassen
- **PUT** `/api/admin/users/<id>/team` – User team aanpassen
- **GET** `/api/admin/club-requests` – Club requests tonen
- **GET** `/api/admin/club-requests/<id>` – Club request detail
- **POST** `/api/admin/club-requests/<id>/review` – Request reviewen
- **DELETE** `/api/admin/clubs/<id>` – Club verwijderen
- **GET** `/api/admin/users/<id>/ladder-memberships` – Ladder memberships
- **DELETE** `/api/admin/users/<id>/teams/<tid>` – User uit team verwijderen
