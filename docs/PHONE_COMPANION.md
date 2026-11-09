# Phone companion mode (optional): Galaxy A35 → Windows laptop over Tailscale

Use your phone's browser as a front end for the Local PII Shield running on your laptop.
Detection (rules + local GLiNER) runs **only on the laptop**. The phone sends text over your
private, encrypted Tailscale network (tailnet) and receives spans and the sanitized result.

The laptop-only workflow is unchanged: without `--trusted-host` the server behaves exactly as before.

## How it stays private

- The Python server still binds to `127.0.0.1:8765` only. It never listens on Wi-Fi/LAN.
- **Tailscale Serve** (not Funnel) gives the laptop a private HTTPS address,
  `https://<laptop>.<tailnet>.ts.net`, reachable only from devices signed in to your tailnet.
  It forwards requests to `127.0.0.1:8765`.
- The server accepts exactly one extra name, the one you pass with `--trusted-host`, both as the
  `Host` and as an `https://` same-origin `Origin`. Every other host and origin is still rejected (403).
  `X-Forwarded-*` headers are ignored. No CORS headers are sent.
- Nothing is stored or logged. The size, time and JSON-only limits are unchanged.
- **Never** use `tailscale funnel`, ngrok, router port-forwarding or any public tunnel. Those would put the app on the internet.
- Anyone signed in to your tailnet can open the page. Keep the tailnet to your own devices,
  or restrict access with Tailscale access controls.

## One-time setup

### Laptop (Windows 11, PowerShell)

1. Install Tailscale. Either use the official installer from the Tailscale website, or run:
   ```powershell
   winget install --id Tailscale.Tailscale -e
   ```
2. Sign in from the system-tray icon, or run:
   ```powershell
   tailscale up
   ```
3. In the Tailscale admin console, under **DNS**, make sure **MagicDNS** is on and **HTTPS Certificates** are enabled.
   Serve needs both.
4. Find the laptop's Tailscale name:
   ```powershell
   (tailscale status --json | ConvertFrom-Json).Self.DNSName.TrimEnd('.')
   ```
   It looks like `my-laptop.tail1234.ts.net`. The commands below call it `$TS`.

### Phone (Samsung Galaxy A35)

1. Install **Tailscale** from the Google Play Store.
2. Open it and sign in with the **same account** as the laptop.
3. Allow the VPN connection request, and make sure the switch shows **Connected**.

## Each session

Laptop, in the project folder. Use two PowerShell windows.

**Window 1: start the app with companion mode.**
```powershell
$TS = (tailscale status --json | ConvertFrom-Json).Self.DNSName.TrimEnd('.')
.\scripts\start_app.ps1 -TrustedHost $TS
```
The equivalent direct command is:
```powershell
.\.venv\Scripts\python.exe -m pii.server --trusted-host $TS
```

**Window 2: publish the app privately on the tailnet.**
```powershell
tailscale serve --bg http://127.0.0.1:8765
tailscale serve status    # should show https://<laptop>.<tailnet>.ts.net (tailnet only) -> http://127.0.0.1:8765
tailscale funnel status   # must NOT list this app
```
The first time you run it, `tailscale serve` may print a link asking you to enable HTTPS. Follow it, then run the command again.

**On the phone:**
1. Open Chrome.
2. Go to `https://<laptop>.<tailnet>.ts.net` (the `$TS` name).
3. A green "Phone companion mode" notice appears under the title.
4. Use the app as usual: Detect → review spans → select text to add or adjust → Sanitize → Copy.

The laptop's own browser can keep using `http://127.0.0.1:8765` at the same time.

## Shut down

```powershell
tailscale serve --https=443 off   # stop publishing (or: tailscale serve reset, which removes ALL Serve settings)
```
Then press Ctrl+C in Window 1 to stop the app. If you want, run `tailscale down` to disconnect the laptop from the tailnet.

## Troubleshooting

| Phone shows | Meaning / fix |
|---|---|
| "Cannot reach the laptop…" / "Laptop not reachable." | The laptop is asleep or offline, Tailscale is disconnected on one device, or `pii.server` stopped. |
| "The server did not answer correctly (HTTP 502)…" | Serve is running but the app is not. Start Window 1 again. |
| `forbidden` (403) | The server was started without `--trusted-host`, or with a different name than the one in the phone's address bar. |
| "Local model … loading…" | Wait. Meanwhile, Auto mode uses rules only and says so. |
| "did not answer within 90 seconds" | The text is very long or the laptop is busy. Try shorter text or **Rules only**. |
| Copy shows "Clipboard blocked…" | The output is selected. Long-press and choose Copy. |

## Not covered

Only devices on your own tailnet are supported. The app has no user accounts or per-user access control beyond Tailscale itself.
