<!-- rapid-topology: web-desktop-backend -->
# Web Desktop Backend

A web app in `frontend/` and a client in `desktop/` share `backend/`. A single full-stack framework uses `web/`. Operators install an app and administrators use the browser.

## Data and boundaries
Keep business rules separate from the window toolkit. Use per-user data folders. Version local schemas, back up before migration and test recovery after interruption.

Use one versioned HTTPS API contract. The backend owns the server database, authorization and privileged operations. Support older installed clients during rollout. Define retry keys, the authoritative record and how to reconcile conflicting edits when reconnecting.
