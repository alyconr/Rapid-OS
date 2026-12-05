<!-- rapid-topology: mobile-only -->
# 🏗️ TOPOLOGY: MOBILE APP

## ARCHITECTURE
- **Type:** One mobile app, distributed through the App Store and Google Play. There is no server of your own.
- **Data:** lives on the device (a local database or key-value storage). The app works offline by default.
- **Minimum OS version:** decided once and written in the app configuration; raising it is a product decision.

## DATA STRATEGY
- **Nothing in the binary is secret.** Anyone can unpack an app: API keys, tokens and business rules that ship in it are public. A third-party service that needs a secret key needs a server: an API of your own or a managed backend.
- **Sensitive data on the device** (tokens, personal data) goes in the platform's secure storage (Keychain, Android Keystore), never in plain preferences or files.
- **Backups and migrations:** the local schema is versioned; an update migrates the data of the previous version instead of dropping it.
