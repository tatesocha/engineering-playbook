# Class: ssrf

Server-side request forgery: the server fetches a URL an attacker chose, reaching internal services, cloud metadata, or other tenants' resources with the server's network position and credentials.

## Check

1. **Who controls the URL.** Trace every `fetch`, `axios`, `requests`, `httpx`, `urlopen` back to its URL. Fixed hosts are fine. A URL from a request body, query string, user profile, uploaded document, webhook config, or model output is the surface.
2. **Validation.** Scheme allow-list (`https` only), host allow-list where possible, and a block on private, loopback, link-local (`169.254.169.254`), and IPv6 equivalents, checked after DNS resolution and again after every redirect.
3. **Redirects.** `fetch` follows redirects by default. A validated public URL that redirects to an internal one bypasses a pre-check. Use `redirect: "manual"` or re-validate.
4. **Credentials riding along.** A fetch that attaches the server's API key, GitHub token, or cookies to a caller-chosen host leaks the credential.
5. **Edge runtimes.** Cloudflare Workers cannot reach a private network, but can reach other public services with your credentials, and can be used to amplify. Still check credential forwarding.

## Search starts

```bash
rg -n "fetch\(|axios\.|requests\.(get|post|request)|httpx\.|urlopen\(" --glob '!*test*'
rg -n "redirect\s*:|allow_redirects|follow_redirects"
rg -n "Authorization|Bearer|token" -g '*.ts' -g '*.js' -g '*.py' | rg -i "fetch|request"
```

## True positive looks like

`functions/api/preview.js:30` fetches `body.url` with `fetch(body.url, { headers: { Authorization: env.API_KEY } })`. An attacker points it at their own server and receives the key.

## Common false positive

The URL host comes from a constant (`https://api.github.com`) and only the path carries input, with the path segment encoded.

## Fix and test

Allow-list hosts; resolve and block private ranges; disable or re-validate redirects; never forward credentials to a caller-chosen host. Test: request `http://169.254.169.254/` and a public URL that 302s to it; assert both are refused.
