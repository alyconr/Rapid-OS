<!-- rapid-topology: desktop-backend -->
# Desktop Backend

An installed client in `desktop/` and a private API in `backend/`. Shared data and server-side business policies.

## Data and boundaries
Keep business rules separate from the window toolkit. Use per-user data folders. Version local schemas, back up before migration and test recovery after interruption.

Use one versioned HTTPS API contract. The backend owns the server database, authorization and privileged operations. Support older installed clients during rollout. Define retry keys, the authoritative record and how to reconcile conflicting edits when reconnecting.
