---
name: codex-tailnet-proxy
description: Use when routing selected apps through a proxy.
version: 1.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [network, proxy, tailscale, mobile]
    related_skills: [remote-network-diagnostics, server-security-hardening]
---

# Selective client proxy routing

## When to Use

Use for deploying or diagnosing selective egress for desktop and mobile clients. Distinguish application-native proxy settings, OS-level app selection, and domain rules before choosing a mechanism.

## Procedure

1. Pin down the intended client and rule. Record which apps must use the proxy, which must go direct, and whether opening the same service in a browser follows the app rule or the domain rule. Distinguish automatic connection from no system tunnel. Respect the user's stated device priority (for example, iPhone); explain the closest feasible option before proposing a device switch.
2. Prefer a native app proxy when supported; otherwise select OS per-app routing for strict separation, or domain rules only if the user accepts shared domains affecting other apps. Check the actual client's protocol support and whether it honors OS proxy settings; the UI and a backend worker can use different network stacks. Keep standard sign-in on the client and leave working clients on the server on their existing routes.
3. Discover the current route and access scope before deployment. Reuse a private overlay when compatible with the no-manual-VPN requirement. If a client must connect from the public internet, confirm listener scope before publishing, require authentication and destination restrictions appropriate to the protocol, and isolate the service from existing gateways. Do not silently switch private publication to public exposure. Do not log credentials or decrypted payloads.
4. Verify in layers: active and enabled service, actual bind and publication, accepted and rejected sources/destinations, then the real client operation. Test with the unrelated VPN off and the intended transport still on. Require an authenticated app operation on the original device and correlate it with route evidence; in mobile split routing also verify a direct control app. A server-only probe or hostname-only connection may prove reachability or UI traffic, but cannot by itself prove the requested operation used the route. Treat an app's «Подключено» badge the same way: if the operation stalls, correlate a fresh attempt with the application-protocol handshake and upstream relay before changing routing. Report partial verification explicitly until client acceptance.

## References

- `references/windows-tailnet-connect.md` — verified Windows Codex setup, private Serve publication, and route diagnostics.
- `references/mobile-selective-routing.md` — iPhone and Android decision points and mobile acceptance tests; options there are not deployment results.