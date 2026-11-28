# Blog API

A Django REST Framework API with JWT authentication, blog posts, categories, comments, likes, search, pagination, and Swagger documentation.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Swagger UI: `http://127.0.0.1:8000/api/docs/`  
OpenAPI schema: `http://127.0.0.1:8000/api/schema/`  
Django admin: `http://127.0.0.1:8000/admin/`

## Endpoints

| Method | Endpoint | Access |
| --- | --- | --- |
| POST | `/api/auth/register/` | Public |
| POST | `/api/auth/token/` | Public; returns access and refresh tokens |
| POST | `/api/auth/token/refresh/` | Public |
| GET | `/api/categories/` | Public |
| POST | `/api/categories/` | Admin |
| GET, POST | `/api/blogs/` | Read public; create authenticated |
| GET, PUT, PATCH, DELETE | `/api/blogs/{id}/` | Read public; modify by author |
| GET, POST | `/api/blogs/{id}/comments/` | Read public; create authenticated |
| GET, PATCH, PUT, DELETE | `/api/comments/{id}/` | Read public; modify by author |
| POST, DELETE | `/api/blogs/{id}/like/` | Authenticated |

Send JWTs using `Authorization: Bearer <access-token>`. Blog listing accepts `search` (title, content, category, author), `ordering` (`created_at`, `updated_at`, `title`), and `page` query parameters. Responses use page-number pagination with 10 items per page.

## Configuration

For deployment, set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and `DJANGO_ALLOWED_HOSTS` (comma-separated host names). The bundled key and SQLite database are for local development.

## Tests

```powershell
python manage.py test
```
