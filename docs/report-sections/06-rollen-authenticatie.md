
# 6. Rollen En Authenticatie

## JWT Authenticatie

Na login krijgt de frontend een JWT. De token bevat:

- `sub`: user id.
- `email`.
- `first_name`.
- `is_admin`.
- `iat`: uitgegeven op.
- `exp`: vervaltijd.

Protected routes gebruiken `@token_required`. De decorator controleert de `Authorization: Bearer <token>` header en zet de decoded payload op `g.current_user`.

## Admin Guard

Admin routes gebruiken ook `@admin_required`. Deze checkt `g.current_user["is_admin"]`. Zonder adminrechten geeft de API `403`.

## Rollen

| Rol | Rechten |
| --- | --- |
| Gast | Registreren, login en password reset starten. |
| Ingelogde speler | Profiel beheren, clubs bekijken, join requests sturen, teams beheren, availability invullen, matches spelen en friendly matches gebruiken. |
| Club admin | Leden bekijken, join requests reviewen en ladders aanmaken voor eigen club. |
| Site admin | Users, clubs, teams en club requests beheren via admin endpoints. |

## Belangrijke Security Checks

- Wachtwoorden worden gehashed opgeslagen.
- JWT is verplicht voor bijna alle `/api/...` routes.
- Niet-admins zien alleen matches waarbij hun eigen team betrokken is.
- Matchacties vereisen dat de user in een betrokken team zit, behalve bij site admin.
- Club admin functionaliteit controleert `member.is_admin` voor die club.
- Password reset tokens verlopen en kunnen maar een keer gebruikt worden.

## Beperkingen

- Globale site admin staat op `users.is_admin`.
- Club admin staat apart op `member.is_admin`.
- Dit is functioneel, maar in een grotere app zou een expliciet permissiemodel overzichtelijker zijn.

