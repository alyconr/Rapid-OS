<!-- rapid-topology: mobile-desktop-backend -->
# Mobile Desktop Backend

Apps in `mobile/` and `desktop/` share an API in `backend/`. Field teams and desktop operators use the same records.

## Data and boundaries
Keep business rules separate from the window toolkit. Use per-user data folders. Version local schemas, back up before migration and test recovery after interruption.

Use one versioned HTTPS API contract. The backend owns the server database, authorization and privileged operations. Support older installed clients during rollout. Define retry keys, the authoritative record and how to reconcile conflicting edits when reconnecting.
