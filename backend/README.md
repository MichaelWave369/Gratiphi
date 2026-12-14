# First Voice development API

Python 3.11+, SQLite, standard library. Run from backend with GRATIPHI_ADMIN_TOKEN set to a strong secret and python server.py. The server binds loopback only. Configure GRATIPHI_ORIGIN to the exact frontend origin (GitHub Pages origin is https://michaelwave369.github.io, without the path). Keep the token server-side; never put it in Vite variables or public commits.

GET /entries returns approved entries only. POST /entries accepts JSON {"body":"..."} and returns a pending receipt. GET /moderation and POST /moderation require Authorization: Bearer TOKEN; decisions accept {"id":"...","status":"approved"} or rejected.

Development only: no public exposure until HTTPS proxy, request timeouts, rate limits, queue abuse controls, retention/removal process, persistent volume, backup and moderation staffing are verified. Origin checks are not authentication or bot protection. No deployment provider selected. 
