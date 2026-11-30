# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x (latest patch) | ✅ |

## Reporting a vulnerability

Please **do not** open a public issue for security problems.

Report them privately through GitHub's
[private vulnerability reporting](https://github.com/Pankaj2848-Up/open-source-developer-toolkit/security/advisories/new)
(Security tab → "Report a vulnerability"). If that option is not available,
open a public issue titled "Security contact request" **with no details** and
the maintainer will arrange a private channel. Include:

- the version (`odtk --version`) and Python version,
- the command you ran and a minimal input that reproduces the problem
  (with any real secrets removed),
- what happened and what you expected.

You can expect an acknowledgement within 7 days. Once a fix is ready it will be
released and credited in the changelog unless you prefer to stay anonymous.

## What counts as a security issue here

Because `odtk env` is designed never to reveal secrets, **any way to make it
print, log or otherwise leak a value from a `.env` file is treated as a security
vulnerability**. Other examples: writing outside the requested output path,
or overwriting a file without `--force`/`--in-place`.
