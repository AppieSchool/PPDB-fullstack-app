# MatchUp - Project Report

**Project:** MatchUp - Web-based Club Ladder  
**Course:** Programming Project Databases, University of Antwerp  
**Team:** Team 5  
**Teamleden / contributors uit Git:** Abdirahman Gurey, Nils Van de Velde ,Ilyas Sefiani, Ahmed Meiyaki, Etienne El Hachem, Can Demet


## Leeswijzer

Dit report is opgesplitst zodat elk onderdeel apart gelezen kan worden. Elke section heeft bovenaan en onderaan een link terug naar dit overzicht.

| Section | Inhoud |
| --- | --- |
| [1. Project en technologieen](report-sections/01-project-technologieen.md) | Korte appbeschrijving, doel en tech stack. |
| [2. Functionaliteiten](report-sections/02-functionaliteiten.md) | Wat de gebruiker concreet kan doen in de app. |
| [3. Database design](report-sections/03-database-design.md) | Tabellen, relaties, constraints en ERD. |
| [4. REST API routes](report-sections/04-rest-api-routes.md) | Belangrijkste backend endpoints per domein. |
| [5. Ranking en scheduling](report-sections/05-ranking-scheduling.md) | ELO/ranking, matchmaking en matchplanning. |
| [6. Rollen en authenticatie](report-sections/06-rollen-authenticatie.md) | JWT, guards en rechten per rol. |
| [7. Installatie](report-sections/07-installatie.md) | Lokale setup, tests, PDF-export en deployment. |

## Korte Samenvatting

MatchUp is een Flask + React + PostgreSQL webapp voor club ladders. Spelers registreren, joinen clubs, vormen teams, vullen beschikbaarheid in, plannen matches en dienen scores in. De ladder ranking wordt bijgewerkt met een ELO-achtig systeem zodra een uitslag door beide partijen bevestigd is.

## PDF Export

Voor een PDF-versie kan de Markdown documentatie met PyCharm/VS Code preview worden geprint naar PDF. Voor een volledige samengestelde PDF is Pandoc het meest betrouwbaar; de exacte command staat in [7. Installatie](report-sections/07-installatie.md#pdf-maken-van-de-documentatie).
