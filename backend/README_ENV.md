Environment setup
=================

This project supports loading environment variables from a local `.env` file for development convenience. **Do not** commit real secrets to the repository.

Steps:

1. Copy the example file to `.env` at the repository root (or backend root) and add your keys:

   Windows (cmd.exe):

   ```cmd
   copy .env.example .env
   ```

   macOS / Linux:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and set your `GOOGLE_API_KEY` (and optionally override the Gemini model):

   ```text
   GOOGLE_API_KEY=YOUR_REAL_KEY_HERE
   GOOGLE_GENAI_MODEL=gemini-1.5-pro
   ```

3. Install Python dependencies and restart the Django server so the env vars are picked up:

   ```bash
   cd backend
   pip install -r requirements.txt
   python manage.py runserver
   ```

Notes:
- The application looks up `GOOGLE_API_KEY` (and optional `GOOGLE_GENAI_MODEL`) from the process environment via `python-dotenv` integration in `backend/backend/settings.py`.
- For CI / production, prefer platform secrets (Azure Key Vault, Heroku config vars, GitHub Actions secrets, etc.) rather than a `.env` file.
