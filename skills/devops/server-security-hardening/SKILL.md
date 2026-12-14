---
name: server-security-hardening
description: Use when auditing or hardening an Internet-facing server.
---

# Linux Server Security Hardening

## Operating rule

Treat hardening as a live change with lockout risk. Inspect first, preserve the management path, make the smallest persistent change, and verify both local function and external exposure before reporting completion.

## Procedure

1. Establish the real exposure surface.
   - Inspect listeners with `ss -lntup` and map each PID to its command, parent, cgroup, and working directory.
   - Test the public IP and relevant ports; a loopback check alone does not prove that a service is closed externally.
   - Inspect firewall/security-group state when privileges and provider access allow it. State explicitly when either layer could not be read.
   - Separate loopback-only, private-overlay, and public listeners in the findings.

2. Inspect the controls that determine persistence.
   - Identify system or user systemd units, containers, supervisors, environment files, and startup scripts before killing a PID.
   - Change the owning persistent configuration rather than stopping a process that will restart with the old bind address.
   - For a service that need not be public, prefer binding it to `127.0.0.1`; use a firewall or cloud security group as an additional layer, not as a substitute for a safe bind.

3. Protect secrets while editing configuration.
   - Never use a generic patch/read operation on a secret-bearing `.env` file when its diff or output may reveal adjacent values.
   - Perform a key-targeted edit with a script that prints only status, never the file content or replacement secret.
   - If tool output exposes a credential, rotate every credential that can be rotated immediately, restart dependent services, verify recovery, and disclose the residual credential that requires owner-side rotation.

4. Apply the change safely.
   - For user services, edit the user unit or its environment source, then run `systemctl --user daemon-reload` and restart only the affected units.
   - For SSH, firewall, routing, or provider security-group changes, preserve an existing session or out-of-band console until a second connection succeeds.
   - For Ubuntu security patching, verify the release, available package sources and existing automation before choosing commands. If `unattended-upgrades` is absent, preview installation with `apt-get -s install --no-install-recommends unattended-upgrades`. Treat tool installation, manual patching and scheduled patching as separate changes. Check the effective `APT::Periodic::Update-Package-Lists` and `APT::Periodic::Unattended-Upgrade` values with `apt-config dump`; an existing local policy can override package defaults. If installation prompts about a modified `/etc/apt/apt.conf.d/20auto-upgrades`, compare the local and proposed values before advising which version to keep; preserve the local policy unless a change was approved. If APT aborts at confirmation, check `dpkg --audit` and the package status before retrying; use `--assume-yes --no-remove` for an explicitly reviewed install plan, and tell the user that these flags do not answer configuration-file prompts. Refresh indexes with `sudo apt update`, inspect `sudo unattended-upgrade --dry-run --debug` (allowed origins and proposed packages), then use `sudo unattended-upgrade --verbose` for the reviewed scope. Do not equate the total from `apt list --upgradable` with the security update plan or substitute a release upgrade.
   - When reconciling prior maintenance, compare `/var/log/apt/history.log*` (including `Commandline`) with actual `upgrade`/`install` entries in `/var/log/dpkg.log*` and installed/candidate versions from `apt-cache policy`. APT history can show `Upgrade:` entries for `unattended-upgrade --dry-run`; installing the updater or refreshing indexes also does not apply the proposed security patches.
   - Before patching or planning a reboot, verify a usable recovery copy and console access; keep an SSH session open because package changes can restart services. Compare `uname -r` with installed kernel images from `dpkg-query -W` and the installed kernel metapackage's candidate from `apt-cache policy`. Check the metapackage separately with `apt-get -s install --no-remove --no-install-recommends <installed-kernel-metapackage>` when `apt-get upgrade` keeps it back; new kernel images require new dependencies. Preserve a bootable fallback. After installation, check `/run/reboot-required`, installed images and affected services. Reboot in a separate approved step, then verify the running kernel and live services; rebooting before a new image is installed does not apply a kernel update.
   - Do not claim package patching was completed when `sudo` or provider privileges blocked it. Complete all unprivileged hardening first, then give the exact privileged command and residual risk.

5. Verify completion from both sides.
   - Confirm the listener address with `ss -lntp`.
   - Confirm the local health endpoint or expected HTTP status.
   - Confirm the same port is unreachable through the public address from an external vantage point when possible; a self-connect through the public IP is useful but may not model every cloud firewall path.
   - Confirm service state and enablement so the fix survives restart.
   - Re-read logs after restart for bind errors, dependency failures, or authentication regressions.

6. Expose temporary demo applications through a narrow gate.
   - Bind the application to `127.0.0.1` and publish it through an outbound HTTPS tunnel or an authenticated reverse proxy; do not open the application port on `0.0.0.0` merely to obtain a shareable link.
   - Use a separate demo database and state explicitly that production or sensitive data must not be uploaded while the application still has demo identity/RBAC.
   - Put an access gate in front of the whole application. Verify the public path returns `403` without access, establishes a cookie or session through the gated entry point, and returns `200` for both the SPA root and API afterward.
   - Never let a query-string access token reach request logs. Disable access logging before the first gated request or use a header/cookie bootstrap; if a token appears in tool output or logs, rotate it immediately and restart the protected service.
   - Confirm both the application and tunnel processes remain supervised or intentionally persistent, and confirm the application listener remains loopback-only with `ss -ltnp`.
   - Label account-less quick tunnels as temporary and without an uptime guarantee; use a named tunnel, stable domain, and real authentication for durable or production access.

7. Prioritize controls by risk reduction.
   - First: security updates, key-only SSH, no direct root login, restricted public listeners, and firewall/security-group allowlists.
   - Next: TLS/reverse proxy, rate limiting, Fail2ban/CrowdSec where appropriate, secret rotation, and application-level authorization review.
   - Treat SSH tarpits such as Endlessh as optional telemetry/noise reduction only; they do not replace patching, authentication hardening, or network access control.

## Reporting

Report three things plainly:
- what was verified and changed;
- what remains exposed or unverified;
- the single next action with the largest risk reduction.

Never describe a port as closed merely because the application stopped responding locally; cite the listener state and public-path test.