# 🛒 Shop API - Django Rest Framework

## 📘 Description
Backend for online shop with gaming accessories that handle users, carts, order and points system

## ⚙️ Local run
  #to backend this shop in Local:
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
=======
```bash
 # 1. Copies the entire repository git clone:
git clone https://gitlab.com/kacperkubiak.magik/django-backend-online_store 

 # 2. Enter the folder:
cd django-backend-online_store
>>>>>>> 9a05a1f1d58de7ccc54fc8b0056d54cb6f58da5e

 # 3. Install all required libraries in your Python virtual environment:
pip install -r requirements.txt

 # 4. Run migrations:
python manage.py migrate

 # 5. Run server: 
python manage.py runserver
```

 ## 📌 List of all endpoints
| Endpoint | Method | Description |
|-----------|-------|-------------|
| `/api/register/` | POST | User registration |
| `/api/token/` | POST | Obtain JWT token |
| `/api/token/refresh/` | POST | Refresh your token |
| `/api/products/` | GET | List all products |
| `/api/carts/` | GET / PUT / POST | Retrieve, update or create user's cart |
| `/api/orders/` | GET / POST | List all user's orders or create new one | 
| `/api/orders/{id}/paid/` | POST | Mark order as paid |
| `/api/accounts/{id}/` | GET | Retrieve user's account |
> for detailed  explanation and examples of each endpoints, see the project wiki 

 ## 👤 Project created by
Kacper Kubiak