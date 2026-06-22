# MatchUp - Web-Based Club Ladder

A web-based ladder system for tennis and padel clubs. Players register, join clubs, form teams, fill availability, schedule matches, and submit scores. Rankings update automatically via a simple ELO system once match results are confirmed.

**Course:** Programming Project Databases, University of Antwerp  
**Team:** Team 5  
**Team Members:** Abdirahman Gurey, Nils Van de Velde, Ilyas Sefiani, Ahmed Meiyaki, Etienne El Hachem, Can Demet

---

## 🚀 Quick Start

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py #for development
```

Backend runs on `http://localhost:5000`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:5173`

### Database Setup

```bash
psql -U postgres -c "CREATE USER app WITH PASSWORD 'your_password';"
psql -U postgres -c "CREATE DATABASE matchup OWNER app;"
```
See the full report for detailed documentation on database design, API routes, and implementation details:
## [Project Report](docs/project-report.md)

## 📄 License

This project was created for the Programming Project Databases course at University of Antwerp.
