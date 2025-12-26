# 🛒 Gaming Accessories Shop - REST API

> Full-featured e-commerce backend with cart management, loyalty points system, and order processing. Built with Django REST Framework and containerized with Docker, demonstrating clean architecture, backend best practices, and PostgreSQL integration.

---

## 🎯 What Makes This Project Stand Out

**Business Features:**
- 🛒 Complete shopping cart lifecycle (create → update → checkout → payment → shipping)
- 🎁 Loyalty points system - earn points on purchases, redeem for discounts
- 🎫 Discount coupons with expiration validation
- 📦 Order status tracking (PENDING → PAID → SHIPPED)
- 📊 Automatic inventory management with real-time stock updates

**Technical Excellence:**
- ✅ **50+ parametrized pytest tests** covering edge cases and business logic
- 🏗️ **Clean Architecture** - Services/Validations/Views layer separation
- 🔒 **JWT Authentication** with token refresh and blacklist
- 💾 **Transaction-safe operations** - atomic database writes, no race conditions
- 🐳 Dockerized Setup - web and database in separate containers, PostgreSQL instead of SQLite
- 🎨 **RESTful API design** with proper HTTP methods and status codes

---

## 🛠 Tech Stack

**Framework:** Django 5.2, Django REST Framework  
**Authentication:** JWT (djangorestframework-simplejwt)  
**Testing:** pytest, pytest-django  
**Database:** PostgreSQL (Docker container) 
**Additional Tools:** docker, docker-compose, django-filters, python-dotenv

---

## 🚀 Installation & Setup
```bash
# 1. Clone repository
git clone https://gitlab.com/kacperkubiak.magik/django-backend-online_store
cd django-backend-online_store

# 2. Build and start Docker containers
docker-compose up --build

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Create superuser for admin panel
docker-compose exec web python manage.py createsuperuser

```

API available at: `http://127.0.0.1:8000/api/`

---

## 🧪 Running Tests
```bash
# Run all tests inside web container
docker-compose exec web pytest

# Run tests with verbose output
docker-compose exec web pytest -v

```

---

## 📚 API Overview

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/register/` | POST | User registration |
| `/api/token/` | POST | Obtain JWT token |
| `/api/token/refresh/` | POST | Refresh JWT token |
| `/api/products/` | GET | List all products (with price filtering) |
| `/api/carts/` | GET, POST, PATCH, DELETE | Manage shopping cart |
| `/api/orders/` | GET, POST | View and create orders |
| `/api/orders/{id}/calculate/` | POST | Calculate final price with discounts |
| `/api/orders/{id}/paid/` | POST | Mark order as paid |
| `/api/orders/{id}/shipped/` | POST | Mark order as shipped |
| `/api/accounts/{id}/` | GET | Get account details |
| `/api/accounts/{id}/change_password/` | POST | Change password |
| `/api/accounts/{id}/change_username/` | POST | Change username |

> 📖 **For detailed API documentation with request/response examples, validation rules, and error handling:**  
> **[➡️ See Project Wiki](https://gitlab.com/kacperkubiak.magik/django-backend-online_store/-/wikis/home)**

---

## 🏗️ Project Architecture
```
store/
├── models.py           # Database models (Product, Order, Cart, Account)
├── serializers.py      # DRF serializers
├── views.py            # API endpoints (thin controllers)
├── services.py         # Business logic layer
├── validations.py      # Input validation layer
├── tests.py            # 50+ pytest tests
└── urls.py             # URL routing
```

**Design Pattern:** Service Layer Architecture

- **views.py** - HTTP request/response handling (thin controllers)
- **services.py** - Business logic, transactions, calculations
- **validations.py** - Input validation, security checks, constraints

This separation ensures clean code, testability, and maintainability.

---

## 🎓 Skills Demonstrated

- **Clean Code Architecture** - Service/validation layer separation, single responsibility principle
- **Comprehensive Testing** - Parametrized tests, fixtures, edge case coverage
- **Django Best Practices** - ORM optimization, transactions, model validation
- **REST API Design** - Proper HTTP methods, status codes, error responses
- **Authentication & Security** - JWT tokens, permission classes, input validation
- **Complex Business Logic** - Multi-step workflows, discount calculations, inventory management
- **Docker & Containerization** - Isolated services, PostgreSQL integration, production-ready setup

---

## 📌 Project Highlights

**Why this project stands out among junior portfolios:**

1. **Real-world complexity** - Not just a simple CRUD app. Implements complete e-commerce flow with business rules.

2. **Professional architecture** - Clean separation of concerns that you'd see in production codebases.

3. **Test coverage** - 50+ tests with parametrization. Most junior projects have zero tests.

4. **Transaction safety** - Handles concurrent operations correctly with atomic transactions.

5. **Containerized setup** - Web and database run in separate Docker containers using PostgreSQL.

5. **Complete documentation** - Detailed Wiki with examples for every endpoint.

---

## 👤 Author

**Kacper Kubiak**
- GitLab: [kacperkubiak.magik](https://gitlab.com/kacperkubiak.magik/django-backend-online_store)  
- GitHub: [Guciowsky333](https://github.com/Guciowsky333/django-backend-online_store)