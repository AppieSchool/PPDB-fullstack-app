
# 2. Functionaliteiten

Deze section beschrijft alleen functionaliteiten die in de code terug te vinden zijn.

## Account En Profiel

- Registreren met naam, e-mail, geboortedatum, wachtwoord, gender en optioneel telefoonnummer.
- Login met JWT-token.
- Password reset via tijdelijk reset-token.
- Profiel ophalen en aanpassen.
- E-mail, naam en geboortedatum apart wijzigen.
- Profielstatistieken bekijken.

Screenshots:

![Login page screenshot](../screenshots/login-page.png)

![Profile page screenshot](../screenshots/profile-page.png)

## Clubs

- Clubs oplijsten.
- Join request sturen naar een bestaande club.
- Nieuwe club aanvragen met motivatie en optionele attachments.
- Club admin kan join requests goedkeuren of weigeren.
- Club admin kan clubleden bekijken.
- Club verlaten of verwijderen wanneer de rechten dat toelaten.

Screenshot:

![Clubs page screenshot](../screenshots/clubs-page.png)

## Teams En Ladders

- Teams bekijken.
- Eigen teams bekijken.
- Team aanmaken en team joinen.
- Ladders bekijken binnen de eigen club.
- Solo ladder joinen wanneer `team_size = 1`.
- Club admin kan ladders aanmaken.
- Ladder ranking wordt getoond op basis van gemiddelde ELO van de teamleden.

> Groot verschil tussen Teams en Ladders is dat je bij teams niet alle ladders ziet alleen ladders waar jij aan mee doet. Bij ladders zie je alle ladders binnen je club en kun je joinen als je aan de team_size voldoet.

Screenshots:

![Teams page screenshot](../screenshots/teams-page.png)

![Ladder page screenshot](../screenshots/ladder-page.png)

## Matches

De ladder match flow:

1. Match wordt aangemaakt als `pending`.
2. Beide teams bevestigen de match.
3. Match wordt `confirmed`.
4. Een team dient de score in.
5. Het andere team bevestigt of weigert de score.
6. Na bevestiging wordt de match `completed`.
7. ELO wordt aangepast.

Ondersteunde acties:

- Match aanmaken, bekijken en filteren.
- Match bevestigen of annuleren.
- Scheduling claimen.
- Beschikbare overlappende datums ophalen.
- Datum en tijd definitief plannen.
- Score indienen.
- Score bevestigen of weigeren.

Screenshots:

![Matches page screenshot](../screenshots/matches-page.png)

![Submit results screenshot](../screenshots/submit-results-page.png)

## Friendly Matches

Friendly matches staan los van de ladder ranking. Ze ondersteunen uitnodigen, accepteren/weigeren en score invoeren.

Belangrijkste acties:

- Sporten en kandidaten ophalen.
- Friendly match aanmaken.
- Friendly match accepteren of weigeren.
- Score toevoegen.
- Friendly matches bekijken via de `My Matches` tab.
- Open invites en friendly history bekijken.
- Open friendly match invites verschijnen ook in de notificatiebel.

Screenshot:

![Friendly matches screenshot](../screenshots/friendly-matches-page.png)

## Availability

- Spelers kunnen beschikbaarheid per dag toevoegen.
- Spelers kunnen in weekmodus een volledige maandag-zondag week selecteren.
- In weekmodus kiest de speler de weekdagen waarop dezelfde uren gelden, bijvoorbeeld maandag, woensdag en vrijdag.
- `Repeat for` herhaalt het gekozen tijdslot over meerdere weken.
- De frontend zet een weekschema om naar gewone datum/tijdslots voordat de data naar de backend gaat.
- Spelers kunnen concrete tijdslots verwijderen voordat ze opslaan.
- Na availability updates probeert de backend automatisch matchvoorstellen te maken voor ladders waarin de speler actief is.

## Calendar, Reminders En Notifications

- Calendar endpoint toont availability, ladder matches en friendly matches.
- De calendar gebruikt duidelijke states: geselecteerde dag is een lichte border, availability is een groene dot, ladder match is een oranje dot en friendly match is een blauwe dot.
- In het dagpaneel ziet de gebruiker availability slots en matches voor de geselecteerde dag.
- In weekmodus ziet de gebruiker availability slots en matches voor de geselecteerde week.
- Match rows linken naar `/matches`; friendly match rows linken naar `/friendly-matches?view=matches`.
- iCal-feed is beschikbaar via download en persoonlijke feed token.
- Reminders kunnen per match worden ingesteld.
- Notifications tonen onder andere join requests, team events, team invites, matchbevestigingen en friendly match invites.
- Notificaties worden niet automatisch verwijderd bij het sluiten van de dropdown; de gebruiker verwijdert ze expliciet met het prullenbak-icoon.

Screenshot:

![Calendar page screenshot](../screenshots/calendar-page.png)

![Notifications dropdown screenshot](../screenshots/notifications-dropdown.png)

## Admin

Site admins kunnen:

- Users oplijsten en verwijderen.
- Clubs en teams bekijken.
- Users aan clubs of teams koppelen.
- Club requests bekijken, goedkeuren of weigeren.
- Clubs verwijderen.
- Ladder memberships van users bekijken.

Screenshot:

![Admin page screenshot](../screenshots/admin-page.png)
