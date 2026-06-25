# Rivyou Product Search API

Django REST API with JWT authentication and a three-tier relevance-ranked product search.

---

## Stack

- Django 6.0.6 + Django REST Framework 3.17.1
- SQLite (dev) / PostgreSQL (prod)
- JWT via `djangorestframework-simplejwt`

---

## Setup

### 1. Create and activate virtual environment

**Windows (PowerShell):**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run migrations
```bash
python manage.py migrate
```

### 4. Load product data
```bash
python manage.py load_products --file products_data.csv
```

### 5. Start the server
```bash
python manage.py runserver
```

API is now live at `http://127.0.0.1:8000`

---

## API Endpoints

### Auth (no token required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login, returns JWT |
| POST | `/api/auth/logout` | Logout (blacklist token) |

**Register:**
```json
POST /api/auth/register
{"username": "alice", "email": "alice@example.com", "password": "securepass"}
```

**Login:**
```json
POST /api/auth/login
{"username": "alice", "password": "securepass"}
```
Returns `{ "token": "<jwt>", "refresh": "<jwt>", "user": { "id": 1, "username": "alice" } }`

---

### Products (Bearer token required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/search?q=<query>` | Ranked search |
| GET | `/api/products/<id>` | Single product |
| GET | `/api/products/category/<name>` | Products by category |
| POST | `/api/products/` | Create product (admin only) |

**Search params:**
- `q` — search term (required)
- `limit` — results per page (default 20, max 100)
- `category_filter` — e.g. `Smartphones`
- `page` — page number (default 1)

**Example response:**
```json
{
  "query": "smartphone",
  "total_results": 430,
  "page": 1,
  "limit": 10,
  "results": [
    {
      "id": 5,
      "product_name": "Samsung Galaxy S24 Variant 3",
      "category": "Smartphones",
      "tags": ["5g", "camera", "performance"],
      "relevance_score": 0.95,
      "rank_reason": "Category match"
    },
    {
      "id": 450,
      "product_name": "USB-C Charger Model 1",
      "category": "Chargers",
      "tags": ["fast-charging", "portable", "smartphone"],
      "relevance_score": 0.65,
      "rank_reason": "Tag match (smartphone)"
    }
  ]
}
```

---

## Search Ranking Logic

Three strict tiers — Tier 1 always comes before Tier 2, Tier 2 before Tier 3:

| Tier | Condition | Score |
|------|-----------|-------|
| 1 | `category` matches query | 0.80 – 1.00 |
| 2 | `tags` contain query term | 0.40 – 0.70 |
| 3 | `product_name` or `description` matches | 0.10 – 0.39 |

---

## Running Tests

```bash
python manage.py test products --verbosity=2
```

14 tests — search ranking + auth.

---

## Switch to PostgreSQL

In `rivyou/settings.py`, replace the `DATABASES` block:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'rivyou_db',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

Then run `python manage.py migrate` again.

---

## Loading CSV

```bash
python manage.py load_products --file /path/to/products_data.csv
```

CSV columns expected: `id, product_name, product_description, category, tags`
Tags are comma-separated within the column: `5g,camera,performance`
