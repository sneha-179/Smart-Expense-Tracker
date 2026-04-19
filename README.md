# Smart Expense Tracker

Add an expense like "Zomato order ₹350" and the AI automatically categorizes 
it as Food and Dining. No manual selection needed. At the end of the month 
you get a full spending breakdown by category.

This is a fully working backend API. A frontend can be connected to it directly.

---

## Performance (Actual Test Results)
These are not estimated these are the real outcomes.
| Test | Result |
|---|---|
| Average response time | 13ms across 100 consecutive requests |
| AI accuracy | 97.9% across 100 real Indian expenses |
| Accuracy before optimization | 77.9% |
| Load test | 100 concurrent users, 54 RPS, 0% failure |
| Automated tests | 16 out of 16 passing |

---

## Tech Stack

FastAPI, MySQL, SQLAlchemy, Google Gemini API, JWT, bcrypt, Docker, Pytest, Locust

---

## Getting Started

```bash
# Clone
git clone https://github.com/YOURUSERNAME/smart-expense-tracker.git

# Add environment variables
cp .env.example .env

# Run with Docker
docker-compose up --build

# Open API docs
http://127.0.0.1:8000/docs
```

---

## Environment Variables
DATABASE_URL=mysql+pymysql://root:Sneha%400033@localhost:3306/Expense_tracker
SECRET_KEY=76b5c52594c647b27732d465808de983664435f72474bcdd43e9661f03196298
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
GEMINI_API_KEY=AIzaSyA2zjIgt7mtNERla7rpLW7lNRK9LNWwo3w

Get a free Gemini API key at https://aistudio.google.com

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Create account |
| POST | /auth/login | Login and get token |
| GET | /auth/me | Your profile |
| GET | /categories/ | All your categories |
| POST | /categories/ | Create custom category |
| PUT | /categories/{id} | Rename category |
| DELETE | /categories/{id} | Delete category |
| POST | /transactions/ | Add expense, AI categorizes automatically |
| GET | /transactions/ | All expenses with filters |
| PUT | /transactions/{id} | Edit expense |
| DELETE | /transactions/{id} | Delete expense |
| GET | /transactions/summary/by-category | Spending breakdown |

---

## How AI Works

Gemini API reads the expense title and picks from 18 categories. If Gemini 
fails, a 150+ keyword map built for Indian apps like Zomato, Swiggy, Ola, 
IRCTC, Groww handles it instantly. Accuracy improved from 77.9% to 97.9% 
after optimizing the prompt and expanding the keyword map.

---

## Security

Passwords are bcrypt hashed. Every route requires JWT authentication. User 
data isolation is enforced at the database query level on every single request.

---

## Testing

```bash
cd backend
pytest tests/test_api.py -v
```

Covers authentication, data isolation between users, AI categorization, 
and full transaction CRUD.