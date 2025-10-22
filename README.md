# 🛒 Shop API - Django Rest Framework

## 📘 Description
### Backend for online shop with gaming accessories that handle users, carts, order and points system. All necessary tests are in field tests.

## ⚙️ Local run
to backend this shop in Local:
1. Copies the entire repository git clone:
    `git clone https://gitlab.com/kacperkubiak.magik/django-backend-online_store`
2. Enter the folder:
    `cd django-backend-online_store`
3. Install all required libraries in your Python virtual environment:
    `pip install -r requirements.txt`
4. Run migrations:
    `python manage.py migrate`
5. Run server: 
    `python manage.py runserver`


 ## 📌 List of all the most important endpoints
| Endpoint                                    | Method | Description |
|---------------------------------------------|-------|-------------|
| `/api/register/`                            | POST | User registration |
| `/api/token/`                               | POST | Obtain JWT token |
| `/api/token/refresh/`                       | POST | Refresh your token |
| `/api/products/`                            | GET | List all products |
| `/api/carts/`                               | GET / PUT / POST | Retrieve, update or create user's cart |
| `/api/orders/`                              | GET / POST | List all user's orders or create new one | 
| `/api/orders/{order_id}/paid/`              | POST | Mark order as paid |
| `/api/orders/{order_id}/shipped/`           | POST | Mark order as shipped |   
| `/api/orders/{order_id}/shipped/calculate/` | POST | Counts finnaly order price |
| `/api/accounts/{account_id}/`               | GET | Retrieve user's account |
| `/api/accounts/{account_id}/change_password/` | POST | Change user's password |
| `/api/accounts/{account_id}/change_username/` | POST | Change user's username |
> for detailed  explanation and examples of each endpoints, see the project wiki 

# 👤 Project created by
 * Kacper Kubiak