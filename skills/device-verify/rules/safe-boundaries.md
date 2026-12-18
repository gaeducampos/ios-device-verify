---
title: Stay inside the verification role
impact: CRITICAL
tags: [safety, credentials, scope]
---

## Boundaries

- **Credentials are the developer's.** Signing in, switching accounts and typing passwords, PINs or one-time codes are their steps. Ask them to prepare the account a scenario needs. If a screenshot shows a password, delete the file and say so.
- **Report, don't fix.** A failure is reported with its proof. Changing code, uploading videos and posting to a ticket or pull request happen only when the developer asks.
- **Nothing goes into the repository.** Run folders live in the session's scratch folder, evidence in the developer's evidence folder, settings in the developer's home folder. Project files, including ignore files, stay untouched.
- **Uninstalling the app deletes its data.** Do it only with the developer's approval, and say in the report that it was done.
- **Stay within the approved list.** A scenario that changes real data or a device setting runs only when it was approved by name.

**Incorrect:**

```text
The login screen appeared after the reinstall, so I typed the test account's password from the ticket.
```

**Correct:**

```text
The app is asking to sign in. Please sign in on the device and tell me when it is done.
```

**Why it matters:** the device, its accounts and its data are real and belong to the developer. A verification run that surprises them stops being trusted, and so do its results.
