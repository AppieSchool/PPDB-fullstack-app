# Installatie

Vereisten:

- Python 3.12+
- Node.js 22+
- PostgreSQL 15+
- npm

Backend `.env` voorbeeld:

```dotenv
DB_USER=app
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=matchup
JWT_SECRET=your_jwt_secret
JWT_EXPIRY_HOURS=24
FLASK_DEBUG=true
```

Database:

```bash
psql -U postgres -c "CREATE USER app WITH PASSWORD 'your_password';"
psql -U postgres -c "CREATE DATABASE matchup OWNER app;"
```

Backend:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Standaard URLs:

- Backend: `http://localhost:5000`
- Frontend: `http://localhost:5173`

## Tests

```bash
cd backend
pytest
```

```bash
cd frontend
npm run test:run
npm run test:playwright
```


## PDF Maken Van De Documentatie

### Met Pandoc en LaTeX (aanbevolen)

```bash
pandoc \
  docs/report-sections/01-project-technologieen.md \
  docs/report-sections/02-functionaliteiten.md \
  docs/report-sections/03-database-design.md \
  docs/report-sections/04-rest-api-routes.md \
  docs/report-sections/05-ranking-scheduling.md \
  docs/report-sections/06-rollen-authenticatie.md \
  docs/report-sections/07-installatie.md \
  --resource-path=docs:docs/report-sections:docs/screenshots \
  --toc \
  -s \
  -o docs/matchup-project-report.tex
```

## Deployment

Productieconfig in de repo:

- Nginx serveert `frontend/dist`.
- `/api/` wordt doorgestuurd naar Flask/Gunicorn.
- Gunicorn draait met 3 workers via Unix socket.
- systemd beheert de backend service.
- Domein: `team5.ua-ppdb.com`.
- HTTPS via Certbot/Let's Encrypt.

Deployment bewijs:

![home-page.png](../screenshots/home-page.png)