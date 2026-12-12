# iOS builds on TestFlight (no Mac needed)

Every push to `dev` that changes the iOS app is built, signed and uploaded to
TestFlight by GitHub Actions. Testers get the new build in the TestFlight app on
their phones. Nobody on the team needs a Mac.

The workflow is [`.github/workflows/ios-testflight.yml`](../.github/workflows/ios-testflight.yml).
You can also run it by hand from the repo's **Actions** tab (**iOS TestFlight → Run workflow**).

## How it works

iOS apps can only be built with Xcode, and Xcode only runs on macOS. The build
still runs on a Mac, but GitHub provides it: `runs-on: macos-26` in the workflow
asks GitHub for a real macOS machine (Apple hardware in GitHub's data center)
with Xcode installed. The workflow runs there, and GitHub deletes the machine when
the job ends.

```
You (Windows)          GitHub's Mac (temporary)                 Apple                 Your phones
─────────────          ─────────────────────────────            ─────                 ───────────
git push dev    ──►    1. check out code
                       2. load your cert and profile (secrets)
                       3. xcodebuild archive  (compile + sign)
                       4. upload  ───────────────────────────►  App Store Connect
                                                                 processes the build
                                                                 (~5–30 min)   ───►   TestFlight app:
                                                                                       "Update available"
```

- **Steps 1–4** take about 5–15 minutes on GitHub's Mac. You can watch the logs in the
  **Actions** tab.
- **Apple's processing** takes another 5–30 minutes. After that, everyone in the
  internal testing group can install the build. With automatic updates turned on in
  TestFlight, it installs by itself.
- **The secrets** (certificate, provisioning profile, API key) let that Mac sign the
  app as our team. Apple only lets signed apps run on a real iPhone. Without the
  secrets, the Mac could only compile the code.
- **Build numbers:** each build gets the workflow run number as its build number,
  because TestFlight rejects a build number it has already seen. The version
  (`MARKETING_VERSION`, currently `1.0`) comes from the Xcode project.

### Day-to-day loop

Write code on your device, merge to `dev`, wait about 20–40 minutes, then open TestFlight
and test on your i-phone.

### Trade-offs without your own Mac

- **Slow feedback.** Each change goes through the 20–40 minute cycle. On a Mac,
  the simulator or SwiftUI previews show a change in seconds. That's fine for testing
  releases, but slow for UI work. For heavy UI work, renting a Mac (MacinCloud, AWS EC2
  Mac) is still worth it.
- **CI minutes.** GitHub bills macOS time at a higher rate than Linux. Public repos are
  free. Private repos use up their monthly included minutes quickly. Check the current
  macOS rate on GitHub's billing page. Building only on pushes to `dev` keeps usage down.
- **Compile errors arrive late.** If the code doesn't compile, you find out from the failed
  run in the **Actions** tab, not in an editor. A Swift extension for VS Code helps a
  little on Windows, but it can't check SwiftUI or UIKit code.

## One-time setup

You need a paid Apple Developer account. Every step below can be done on Windows:
the Apple websites, plus OpenSSL and `base64` in Git Bash.

### 1. Register the app

- **Apple Developer portal:** under **Certificates, Identifiers & Profiles → Identifiers**,
  register the bundle ID `app.MusicRoom`. That's the ID the Xcode project uses.
- **App Store Connect:** under **Apps → +**, create a new app with that bundle ID.

### 2. Create a distribution certificate

Generate a private key and a certificate signing request:

```bash
openssl genrsa -out dist.key 2048
openssl req -new -key dist.key -out dist.csr -subj "/CN=MusicRoom Distribution/C=SG"
```

In the portal, go to **Certificates → + → Apple Distribution**, upload `dist.csr`, and
download the `.cer` file. Then turn it into a `.p12`:

```bash
openssl x509 -inform DER -in distribution.cer -out dist.pem
openssl pkcs12 -export -legacy -inkey dist.key -in dist.pem -out dist.p12   # choose a password
```

Keep `-legacy`. Without it, OpenSSL 3 writes a `.p12` the Mac runner can't import.

### 3. Create a provisioning profile

In the portal, go to **Profiles → + → App Store Connect**, choose `app.MusicRoom` and the
certificate from step 2, and download the `.mobileprovision` file.

### 4. Create an App Store Connect API key

In App Store Connect, go to **Users and Access → Integrations → App Store Connect API**
and generate a key with the **App Manager** role. Download the `.p8` file (Apple only
lets you download it once) and note the **Key ID** and the **Issuer ID**.

The workflow uses this key to upload builds, so it never needs anyone's Apple ID
password or 2FA.

### 5. Add the GitHub secrets

From Git Bash, in the repo (needs the `gh` CLI, logged in):

```bash
gh secret set DIST_CERT_P12_BASE64        --body "$(base64 -w0 dist.p12)"
gh secret set DIST_CERT_PASSWORD          --body "<p12 password>"
gh secret set PROVISIONING_PROFILE_BASE64 --body "$(base64 -w0 MusicRoom.mobileprovision)"
gh secret set ASC_KEY_P8_BASE64           --body "$(base64 -w0 AuthKey_XXXX.p8)"
gh secret set ASC_KEY_ID                  --body "<key id>"
gh secret set ASC_ISSUER_ID               --body "<issuer id>"
gh secret set APPLE_TEAM_ID               --body "R6XUH6PV9P"
```

Or add them by hand under **Settings → Secrets and variables → Actions**.

After that, delete the local copies of `dist.key`, `dist.p12` and the `.p8` file, or keep
them in a password manager. Never commit them.

### 6. Set up testers

In App Store Connect, open the app's **TestFlight** tab, create an **internal testing**
group, and add teammates. Each one needs an App Store Connect user and the TestFlight app
on their phone. Internal testers receive each new build automatically.

External testers (people outside the team) also work, but Apple reviews the first build
before they get it.

## Things to know

- **Encryption setting.** The workflow tells Apple the app uses no non-exempt encryption
  (`ITSAppUsesNonExemptEncryption=NO`). Without it, every build waits for someone to
  answer the export-compliance question in App Store Connect. That's correct as long as
  the app only uses standard HTTPS. Revisit it if we add custom encryption.
- **Yearly renewal.** The distribution certificate and the provisioning profile expire
  after a year. When they do, repeat steps 2–3 and update `DIST_CERT_P12_BASE64`,
  `DIST_CERT_PASSWORD` and `PROVISIONING_PROFILE_BASE64`.
- **Xcode version.** The app targets iOS 26.5, so the runner needs an Xcode that ships
  that SDK. The workflow picks the latest stable Xcode on `macos-26`. If the build fails
  with an SDK or deployment-target error, the runner's Xcode is too old.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `scheme "MusicRoom" not found` | `.gitignore` leaves shared schemes out of git, so CI relies on `xcodebuild` creating one. Commit a shared scheme at `MusicRoom.xcodeproj/xcshareddata/xcschemes/MusicRoom.xcscheme` and stop ignoring `xcshareddata/`. On a Mac, tick **Shared** in **Product → Scheme → Manage Schemes**. Without one, write the file by hand from the target ID in `project.pbxproj`. |
| `security: SecKeychainItemImport: MAC verification failed` | The `.p12` was made without `-legacy`, or the password secret is wrong. Redo step 2. |
| `No profiles for 'app.MusicRoom' were found` | The profile is missing, expired, or doesn't include the certificate in `DIST_CERT_P12_BASE64`. Redo step 3. |
| Upload fails with an authentication error | Check `ASC_KEY_ID`, `ASC_ISSUER_ID` and the key's role (it needs App Manager or higher). |
| Build uploaded but not in TestFlight | Apple is still processing it (up to ~30 min), or it's waiting on export compliance. Check the TestFlight tab. |
