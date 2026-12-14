<!-- rapid-topology: desktop-baas -->
# Desktop Baas

A desktop app and a managed provider, both at the project root. Managed identity and shared data.

## Data and boundaries
Keep business rules separate from the window toolkit. Use per-user data folders. Version local schemas, back up before migration and test recovery after interruption.

Keep access in a dedicated adapter. Distribute only public client configuration. Use the signed-in user's token. Privileged work runs in provider functions.
<!-- if supabase -->
Enable row-level security on exposed tables and test the policies in `supabase/`.
<!-- endif -->
<!-- if firebase -->
Test Firestore rules with the emulator. Never ship an Admin SDK or a service account in the desktop package.
<!-- endif -->
