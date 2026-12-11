# Store releases with EAS (Expo)

Starting point for docs/DEPLOYMENT.md for an Expo app. Rapid OS does not build, sign, or publish the app; the pipeline or a person does.

## Target
- **EAS Build** builds the app on Expo's servers, including iOS apps; no Mac or macOS runner is needed.
- **EAS Submit** uploads a build to the App Store (App Store Connect and TestFlight) and Google Play.
- Declare everything in eas.json in the app directory:
  - build profiles: distribution: "internal" creates an APK or IPA that can be installed from a link (internal track); distribution: "store" creates the store build;
  - submit profiles: which store and track each profile uploads to.

## Tracks (the plan's environments)
| Track | Google Play | App Store |
|---|---|---|
| internal | track: "internal" (EAS Submit default) | TestFlight, internal testers |
| beta | track: "beta" for open testing; use the track name for closed testing | TestFlight, external testers |
| production | track: "production"; releaseStatus: "inProgress" with rollout (0–1) enables a staged rollout | App Store version; choose phased release in App Store Connect |

releaseStatus accepts completed (default), draft, halted, and inProgress; rollout is accepted only with inProgress.

## Configuration and secrets
- CI without an interactive session: store the Expo access token in the CI secret manager as EXPO_TOKEN. Never put it in the repository.
- Signing: use credentials managed by EAS (eas credentials) or ones uploaded by the person. Do not version the Android keystore, certificates, or provisioning profiles (add *.jks, *.keystore, *.p12, and *.mobileprovision to .gitignore).
- App Store: use an App Store Connect API key (ascApiKeyId, ascApiKeyIssuerId, and a .p8 file), or the key stored by eas credentials; ascAppId identifies the app.
- Google Play: store the JSON key for a service account with access to the app as a CI secret (serviceAccountKeyPath).

## Commands a person runs (Rapid OS never runs these)
- eas credentials: prepare signing.
- eas build --profile preview: create the first internal build and check that it installs and opens.
- The pipeline runs eas submit after the merge; upload to production happens only after manual approval.

## Verification and rollback
- After publishing, install and open the internal-track build on a real device.
- Google Play rollback: halt the staged rollout in Play Console; users who already updated stay on that version. A fix requires a new build.
- App Store rollback: pause the phased release (it lasts 7 days and can be paused for up to 30 days total). A fix requires a new version.

## Costs
- EAS Free plan: 15 Android builds and 15 iOS builds per month, in a low-priority queue (https://expo.dev/pricing).
- Store accounts: Apple Developer Program, USD 99 per year; Google Play, USD 25 once.

## Official sources
- https://expo.dev/pricing
- https://docs.expo.dev/build/internal-distribution/
- https://docs.expo.dev/accounts/programmatic-access/
- https://github.com/expo/eas-cli/blob/main/packages/eas-json/src/submit/schema.ts
- https://github.com/expo/eas-cli/blob/main/packages/eas-json/schema/eas.schema.json
- https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases/
- https://support.google.com/googleplay/android-developer/answer/6346149
- https://developers.google.com/android-publisher/tracks
- https://developer.apple.com/programs/enroll/
- https://support.google.com/googleplay/android-developer/answer/6112435