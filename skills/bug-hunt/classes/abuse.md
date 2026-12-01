# Class: abuse

Public endpoints that send messages or spend money on someone's behalf: sign-up and waitlist forms, "email me the guide", invites, SMS codes, paid model or API calls, uploads to paid storage. No data is stolen, but an attacker uses your domain and your bill.

## Check

1. **Who can trigger it.** Unauthenticated endpoints that send email or SMS, call a paid API, or store something. List them from the map's `message-send` signals and the entry points.
2. **Bot check actually on.** A Turnstile, reCAPTCHA, or hCaptcha integration is only a control when the client renders it and the server verifies it on every request and fails closed. Check the server flag and the client flag; a check built but switched off is the common case. Verify the token's `action` and `hostname`, not only `success`.
3. **Recipient control.** Can the caller choose the recipient? Then the endpoint can mail anyone. Look for one recipient only, no lists, no `,` or `;`, and a per-recipient cap (one send per address per day, or a confirmation step before anything else is sent).
4. **Rate limits.** Per IP and per recipient, enforced in code or in a platform rule the repo declares (a `wrangler.toml` rate-limit binding, a middleware). A limit that lives only in a dashboard is unverified from the repo; say so.
5. **Consent.** A form that adds an address to a mailing list or sends a welcome needs proof the address owner asked (double opt-in), or the list fills with people who never did.
6. **Paid calls.** Model calls, geocoding, enrichment, and SMS behind an unauthenticated or unmetered route. Check auth, per-user quotas, and max token or size settings.
7. **Origin checks.** An `Origin` check stops other websites from posting through a visitor's browser. It does nothing against a script, so it is never the only control.

## Search starts

```bash
rg -n "api\.resend\.com|resend\.emails|sendgrid|postmark|twilio|nodemailer|send_mail|sendEmail"
rg -n -i "turnstile|recaptcha|hcaptcha|siteverify"
rg -n -i "rate.?limit|ratelimit|429|quota|cooldown"
rg -n -i "origin" -g '*api*' -g '*functions*'
```

## True positive looks like

`functions/api/guide.js:77` emails a PDF to any address in the POST body. The bot check runs only when `TURNSTILE` is `on`, and the page ships with it `off`; nothing caps sends per recipient. A script can make the domain mail the same stranger every few seconds.

## Common false positive

A send that goes only to the signed-in user's own verified address, or only to a fixed internal inbox.

## Fix and test

Switch the bot check on and fail closed; cap per recipient; confirm before adding to a list; meter paid calls per user. Test: post twice for the same recipient and assert the second is refused; post with no bot token and assert nothing is sent.
