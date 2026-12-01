# Class: infra

Containers and platform config: Dockerfiles, `fly.toml`, Modal apps, `wrangler.toml`, Supabase `config.toml`, EAS profiles. The code can be right and the deploy config still exposes it.

## Check

1. **Container user and supply.** Images run as a non-root `USER`. No `curl ... | sh`, no `ADD https://...`; base images pinned to a digest or an exact tag. Multi-stage builds keep compilers, `.git`, and test fixtures out of the final image.
2. **Secrets in images.** No secret in `ARG` or `ENV` (both are readable from the image history), no `.env` copied in, `.dockerignore` excludes `.env*`, keys, and `.git`.
3. **Fly.** Every `[[services]]` or `[http_service]` is meant to be public; internal services use the private network (`.internal` / Flycast) instead of a public port. `force_https = true`. `[env]` holds only non-secret config; secrets live in Fly secrets. Health checks exist, so a bad release fails its checks instead of serving errors.
4. **Modal.** Every `web_endpoint`, `fastapi_endpoint`, `asgi_app`, or `web_server` is public by URL. It checks a token or uses `requires_proxy_auth=True`. Secrets come from `modal.Secret.from_name`, not `from_dict` with literals or `from_dotenv` with a committed file. GPU and long-running functions are behind auth and have timeouts, because an open endpoint is an open bill.
5. **Cloudflare.** `[vars]` in `wrangler.toml` are plain text; secrets are set with `wrangler secret put`. Every binding a deploy needs (KV, D1, R2, queues) is declared in the file, or the next deploy drops it ([case study 4](../../../case-studies/04-meeting-room-agents-and-bridge.md#two-lessons-from-the-same-week)). Routes and custom domains match what is intended to be public.
6. **Supabase config.** `config.toml` auth settings (email confirmation, redirect allow-list, JWT expiry), storage bucket privacy, and edge-function `verify_jwt` per function. A function with `verify_jwt = false` must check its caller itself.
7. **EAS and app config.** Build profiles do not ship a development client or debug flags to production; per-profile env holds only publishable values.

## Search starts

```bash
rg -n -i "^\s*USER|^\s*ADD https?://|curl .*\| *sh|^\s*(ARG|ENV) .*(SECRET|TOKEN|KEY|PASSWORD)" -g '*Dockerfile*'
rg -n "\[\[services\]\]|\[http_service\]|force_https|internal_port|\[env\]" -g fly.toml
rg -n "web_endpoint|fastapi_endpoint|asgi_app|web_server|requires_proxy_auth|Secret\.from_" -g '*.py'
rg -n "\[vars\]|kv_namespaces|d1_databases|r2_buckets|routes" -g 'wrangler.*'
rg -n "verify_jwt|enable_confirmations|additional_redirect_urls" supabase/config.toml
```

## True positive looks like

`modal_app.py:40` exposes `@modal.fastapi_endpoint(method="POST")` that runs a GPU render with no token check and no `requires_proxy_auth`. Anyone who finds the URL runs renders on the owner's account.

## Common false positive

A public Fly or Modal endpoint whose handler checks a signed token on its first line, or a health-check route that returns only a static status.

## Fix and test

Add auth at the edge of each public endpoint, move secrets to the platform's secret store, run as non-root, declare bindings in code. Test: call each public endpoint with no credentials and assert 401; build the image and assert `docker history` shows no secret.
