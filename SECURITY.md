# Security Policy

## Reporting a vulnerability

Do not report vulnerabilities, leaked credentials, account identifiers, PINs, or broker responses in a public issue.

Use the **Report a vulnerability** form in the repository Security tab. Private vulnerability reporting is enabled for this public repository. If the form is unavailable, contact the maintainers through the GitHub profile for [BlackOceanX](https://github.com/BlackOceanX) and share only the minimum technical details needed to reproduce the issue. Do not include real Settrade credentials or personal account data.

Please include:

- Affected version or commit.
- Impact and prerequisites.
- Minimal reproduction steps using demo/sandbox credentials or a redacted configuration.
- A proposed fix, if available.

The maintainers will acknowledge the report and coordinate a fix and disclosure timeline with the reporter. Do not publish exploit details before a fix is available.

## Supported versions

Security fixes are made on the latest release and the default branch. Upgrade to the latest release before reporting an issue when possible.

## Secret handling

Keep `~/.settrade/config.toml`, App Secret, PIN, account numbers, logs, and screenshots private. If a secret is exposed, revoke or rotate it with the broker immediately; removing it from a later commit does not erase it from Git history.
