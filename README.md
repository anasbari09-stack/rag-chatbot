# OMNIA AI Assistant

A Django-based AI assistant for OMNIA School of Business and Technology. The app provides a session-protected chat interface where authenticated users can ask school-related questions and receive grounded answers from Google Gemini.

The current implementation uses a static school context inside the prompt. A ChromaDB-based RAG pipeline is prepared in the codebase, but retrieval is not fully connected to the live chat flow yet.

## Features

- User registration, login, logout, and profile endpoints using Django authentication.
- Session-protected chat page and API endpoints.
- Google Gemini integration using `gemini-2.5-flash`.
- Conversation persistence with separate `Conversation` and `Message` models.
- Multi-turn chat history sent to Gemini for conversation continuity.
- Conversation list, message history, rename, and delete actions.
- Ownership checks so users can only access their own conversations.
- Responsive chat UI with sidebar conversation history.
- Dark/light theme preference stored in `localStorage`.
- Basic markdown rendering for assistant messages.
- Static school knowledge context for horaires, admissions, contacts, rules, payments, scholarships, and programs.
- ChromaDB ingestion and chunking utilities prepared for future RAG integration.

## Technologies

- Python
- Django 6.0.4
- SQLite
- Google Gen AI SDK (`google-genai`)
- Google Gemini API
- ChromaDB
- python-dotenv
- HTML, CSS, and vanilla JavaScript

## Project Structure

```text
backend/              Django project settings and root URLs
chatbot/              Main app: views, auth, models, services, context, RAG helpers
chatbot/rag/          ChromaDB ingestion and chunking utilities
chatbot/data/         School knowledge source text
templates/            Login, register, base, and chat templates
static/               CSS, JavaScript, and images
API_SPEC.md           API notes for chat and conversation endpoints
TESTING.md            Manual API test notes
```

## Installation

1. Clone the repository:

```bash
git clone https://github.com/anasbari09-stack/osbt-ai-assistant-django.git
cd osbt-ai-assistant-django
```

2. Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file in the project root.

```env
SECRET_KEY=replace-with-a-secure-django-secret
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=
GEMINI_API_KEY=replace-with-your-google-gemini-api-key
DATABASE_URL=
```

5. Run database migrations:

```bash
python manage.py migrate
```

6. Optional: create a Django admin user:

```bash
python manage.py createsuperuser
```

## Environment Variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | Yes | Used by Django for cryptographic signing and security features. |
| `DEBUG` | Yes | Set to `True` for local development. Use `False` in production. |
| `ALLOWED_HOSTS` | Production | Comma-separated hostnames allowed to serve the app. |
| `CSRF_TRUSTED_ORIGINS` | Production when cross-origin HTTPS is used | Comma-separated trusted origins, including scheme, such as `https://example.com`. |
| `GEMINI_API_KEY` | Yes | API key used to initialize the Google Gemini client. |
| `DATABASE_URL` | Optional | Optional database URL. If omitted, the project uses local SQLite at `db.sqlite3`. |

The current settings use SQLite at `db.sqlite3` when `DATABASE_URL` is not provided. PostgreSQL-style `DATABASE_URL` values require a PostgreSQL driver such as `psycopg` to be installed before deployment.

## How To Run

Start the development server:

```bash
python manage.py runserver
```

Open the app:

```text
http://127.0.0.1:8000/
```

Collect static files for deployment:

```bash
python manage.py collectstatic
```

Main pages:

- `/login/` - login page
- `/register/` - registration page
- `/chat/` - authenticated chat interface
- `/admin/` - Django admin

Main API endpoints:

- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `POST /api/auth/logout/`
- `GET /api/auth/profile/`
- `POST /api/chat/`
- `GET /api/conversations/`
- `GET /api/conversations/<id>/messages/`
- `DELETE /api/conversations/<id>/`
- `PATCH /api/conversations/<id>/rename/`

## Deployment Preparation

Before deploying or pushing a public GitHub repository:

1. Create a real `.env` file locally from `.env.example`.
2. Keep `.env`, `db.sqlite3`, and `chroma_db/` out of Git.
3. Set `DEBUG=False` in production.
4. Set `SECRET_KEY` to a strong private value.
5. Set `ALLOWED_HOSTS` to the deployed domain names, separated by commas.
6. Set `CSRF_TRUSTED_ORIGINS` when the app is served from HTTPS domains that Django must trust.
7. Set `GEMINI_API_KEY` in the hosting provider's environment variables.
8. Run migrations with `python manage.py migrate`.
9. Run `python manage.py collectstatic` so Django can gather files into `staticfiles/`.

Static deployment is prepared with WhiteNoise, `STATIC_ROOT`, and compressed manifest static storage. `requirements.txt` already includes `whitenoise` and `python-dotenv`.

For many Linux hosting platforms, `gunicorn` is commonly used as the production WSGI server. This project does not add it yet because the final deployment target is not selected. If deploying to PostgreSQL, add a PostgreSQL driver such as `psycopg` and verify `DATABASE_URL`.

RAG/ChromaDB status: the chunking and ingestion pipeline exists, but live chat still uses the static context returned from `chatbot/context_provider.py`. ChromaDB retrieval should be connected through `chatbot/rag/retriever.py` before calling the app a full RAG system.

## AI Integration With Google Gemini

The chat endpoint is implemented in `chatbot/views.py`.

The Gemini client is initialized with:

```python
genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
```

When a user sends a message:

1. The request must come from an authenticated session.
2. The message is validated and limited to 2000 characters.
3. The app loads or creates a conversation owned by the current user.
4. The latest conversation history is formatted for Gemini.
5. A system prompt tells Gemini to act as the official OMNIA assistant, answer only from the provided context, mirror the user's language, and avoid guessing.
6. Gemini is called with `gemini-2.5-flash`, `temperature=0.0`, and `max_output_tokens=800`.
7. The user message and assistant response are saved atomically.

## RAG And ChromaDB Status

RAG/ChromaDB is prepared but not fully connected to the production chat path.

What exists:

- `chatbot/rag/chunker.py` splits documents by section or character size.
- `chatbot/rag/ingest.py` can ingest `chatbot/data/school_data.txt` into a persistent ChromaDB collection at `./chroma_db`.
- `requirements.txt` includes `chromadb`.
- The `Message` model includes `chunks_retrieved` for future retrieval observability.

What is currently active:

- `chatbot/context_provider.py` returns a hardcoded static context and `chunks_count=0`.
- The chat view calls `get_context(...)`, but the ChromaDB retriever is not wired in.
- `chatbot/rag/retriever.py` is currently empty.

To populate ChromaDB manually:

```bash
python -m chatbot.rag.ingest
```

## Authentication, Session, And Security Notes

- Django's built-in user model and session authentication are used.
- Chat, profile, conversation listing, conversation detail, delete, and rename endpoints require authentication.
- Conversation queries filter by both `conversation_id` and `request.user`, preventing users from reading or modifying conversations they do not own.
- Missing or unauthorized conversations return `404`, which avoids revealing whether another user's conversation exists.
- Registration enforces a minimum password length plus uppercase, lowercase, number, and special character requirements.
- Login returns the same error for a wrong username or wrong password.
- `SESSION_COOKIE_AGE` is set to 24 hours.
- `SESSION_SAVE_EVERY_REQUEST=True` refreshes the session expiry on activity.
- `SESSION_COOKIE_HTTPONLY=True` prevents JavaScript access to the session cookie.
- Some JSON endpoints use `@csrf_exempt`. This is convenient during development, but CSRF protection should be restored or replaced with a deliberate API security strategy before production.
- `DEBUG=True` should never be used in production.
- `SECRET_KEY`, `GEMINI_API_KEY`, `db.sqlite3`, and `chroma_db/` should not be committed.

## Screenshots

### Login

![Login page](docs/screenshots/login.png)

### Registration

![Registration page](docs/screenshots/register.png)

### Chat - Light Theme

![Chat light theme](docs/screenshots/chat-light.png)

### Chat - Dark Theme

![Chat dark theme](docs/screenshots/chat-dark.png)

### Conversation History

![Conversation history](docs/screenshots/conversation-history.png)

### Gemini Response

![Gemini response](docs/screenshots/gemini-response.png)

### Mobile View

![Mobile view](docs/screenshots/mobile-view.png)

## Limitations

- ChromaDB retrieval is not fully connected to live chat yet.
- `chatbot/rag/retriever.py` is empty.
- The live assistant uses static context from `context_provider.py`.
- Automated Django tests are not implemented yet; `chatbot/tests.py` is still a placeholder.
- `ALLOWED_HOSTS` is empty and needs deployment configuration.
- Some API endpoints are CSRF-exempt.
- The default database is SQLite, which is suitable for local development but not ideal for production scale.
- The frontend uses vanilla JavaScript and inline template scripts rather than a frontend framework.
- Some project files contain encoding/mojibake in comments or UI text and may need cleanup before a polished release.

## Future Improvements

- Implement `chatbot/rag/retriever.py` and connect ChromaDB retrieval through `context_provider.py`.
- Store and report the actual number of retrieved chunks in `Message.chunks_retrieved`.
- Add automated tests for auth, conversations, chat, and authorization boundaries.
- Add CSRF handling for unsafe requests or move to a token-based API strategy.
- Add production settings for `ALLOWED_HOSTS`, HTTPS, secure cookies, logging, and static file hosting.
- Move from SQLite to PostgreSQL for production.
- Add streaming AI responses for a faster chat experience.
- Add admin tools for updating school knowledge documents.
- Add better error monitoring for Gemini API failures.
- Clean up encoding issues in existing comments and visible French UI strings.

## Author

Anas Bari
