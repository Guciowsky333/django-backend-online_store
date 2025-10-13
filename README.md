# 🛒 Shop API - Django Rest Framework

## 📘 Description
Backend for onlie shop with gaming accessories that handle users, carts, order and points system

## ⚙️ Local run
to backend this shop in Local:
```bash
1. #Copies the entire repository git clone:
 https://gitlab.com/marcin123/sklep-api.git 

2. #Enter the folder:
cd sklep-api.git

3. #Install all required libraries in your Python virtual environmen:
pip install -r requirements.txt
4. #Run migrations:
python manage.py migrate
5. #Run server: 
python manage.py runserver
```

List of all endpoints
| Endpoint | Method |
|-----------|---------|
| `/api/register/` | POST |
| `/api/token/` | POST |
| `/api/token/refresh/` |
| `/api/products/` | GET |
| `/api/carts/` | GET/PUT | 
| `/api/orders/` | GET/POST | 
| `/api/orders/{id}/paid/` | POST |
| `/api/accounts/{id}/` | GET |
You will find an explantion all of this endpoints in wiki

Project created by
Kacper Kubiak