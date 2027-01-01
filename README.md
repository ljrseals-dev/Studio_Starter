# Studio app
Needs Node 22.12+.

    npm install
    npm run dev      # http://127.0.0.1:8080

Production:

    npm run build
    npm start        # http://127.0.0.1:3000

Set XAI_API_KEY in your shell for live AI (.env.example lists the variables).
Without DATABASE_URL the app uses the embedded PGlite database.
Keep it on 127.0.0.1: do not expose it without adding login.
