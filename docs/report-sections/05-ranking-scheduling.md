
# 5. Ranking En Scheduling

## Ranking

Ranking gebruikt `member.elo`. Een member is een user binnen een club, waardoor de rating aan clubdeelname gekoppeld is.

Voor teams gebruikt de ladder het gemiddelde van de ELO van alle teamleden. Teams worden daarna van hoog naar laag gesorteerd.

## ELO Update

De implementatie maakt gebruik van een geavanceerd ELO-systeem met competitive gaming formule en score margin-based K-factor adjustment. Dit is meer uitgebreid dan standaard ELO.

### Team ELO Berekening

Voor teams wordt de ELO berekend met de competitive gaming formule:
```
Team ELO = 0.7 * better_player_elo + 0.3 * worse_player_elo
```

Dit benadrukt de sterkere speler in het team.

### ELO Change Berekening

Bij een bevestigde uitslag wordt per individuele speler de ELO als volgt aangepast:

1. **Scores worden gelezen** uit `score` tabel.
2. **Winnaar bepaald** - home- en away-totaal worden vergeleken.
3. **Team ELO berekend** - voor beide teams met bovenstaande formule.
4. **Score margin multiplier** - berekend op basis van winscore:
   ```
   margin_multiplier = (winner_score - loser_score) / winner_score, capped at [0, 1]
   ```
5. **Expected score berekend** - op basis van ELO-verschil:
   ```
   expected = 1.0 / (1.0 + 10^((opponent_elo - player_elo) / 400))
   ```
6. **K-factor aangepast** op basis van margin:
   ```
   adjusted_k = 32 * (1 + margin_multiplier)
   ```
7. **ELO change voor elke speler**:
   ```
   elo_change = adjusted_k * (actual - expected)
   ```
   waarbij `actual = 1.0` voor winnaar, `0.0` voor verliezer.

8. **De wijziging wordt toegepast** op alle members van beide teams.
9. **`match.elo_applied` flag** voorkomt dubbele verwerking.
10. **`last_activity` timestamp** wordt bijgewerkt voor alle deelnemers.

Dit systeem zorgt ervoor dat:
- Grotere winstmarges meer punten opleveren
- ELO-verschil speelt mee (onverwachte overwinnigen tellen meer)
- Elke speler in het team individueel wordt beloond/bestraft

## Availability

Spelers vullen beschikbare datums en tijdslots in:

- `availability`: beschikbare dagen.
- `availability_slot`: start- en einduren op een dag.

De frontend ondersteunt twee invoermodi:

- Dagmodus: een speler voegt een tijdslot toe voor een geselecteerde dag.
- Weekmodus: een speler selecteert een maandag-zondag week, kiest een of meerdere weekdagen en herhaalt hetzelfde tijdslot voor een aantal weken.

Weekmodus blijft frontend-only. De frontend zet het weekschema om naar concrete `availability_slot` records voordat er opgeslagen wordt. Daardoor blijft de backend simpel en werkt matchmaking met dezelfde data als voor gewone dag-slots.

Deze data wordt gebruikt om automatische matchvoorstellen en scheduling-info te maken.

## Automatische Matchmaking

`backend/matchmaking.py` bouwt voorstellen per ladder:

1. Teams van de ladder ophalen.
2. Alleen volledige teams meenemen volgens `sport.team_size`.
3. Beschikbaarheid per team berekenen als overlap van alle teamleden.
4. Teams combineren die minstens een gedeelde datum hebben.
5. Open bestaande matches tussen dezelfde teams overslaan.
6. ELO-gap berekenen.
7. Sorteren op laagste ELO-gap en vroegste datum.
8. Pending matches aanmaken als de gebruiker de preview accepteert.

Routes:

- `POST /api/matches/matchmake/preview`
- `POST /api/matches/matchmake`

## Match Scheduling

Een pending match wordt concreet gepland via een scheduler:

1. Speler claimt scheduling met `/claim-scheduling`.
2. Backend bewaart `scheduled_by`.
3. Scheduler vraagt `/scheduling-info` op.
4. Backend toont overlappende datums en contactinfo van andere spelers.
5. Scheduler kiest datum en tijd via `/schedule`.
6. Backend controleert opnieuw of alle spelers nog beschikbaar zijn.
7. Bij conflict volgt `availability_conflict`; anders worden `date` en `match_time` opgeslagen.

Screenshot:

![Scheduling flow screenshot](../screenshots/demo-flow-scheduling.png)

