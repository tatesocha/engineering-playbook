# Class: mobile

React Native and Expo apps: the binary and everything in it belong to the attacker, deep links are an input channel, and client checks are advice.

## Check

1. **Client-only enforcement.** Paywalls, feature gates, roles, or limits checked only in the app. The API must enforce them; the app can be patched or bypassed with a direct API call.
2. **Bundled secrets.** Anything in `EXPO_PUBLIC_*`, `app.json`/`app.config.*` `extra`, or the JS bundle is public. Only publishable keys belong there.
3. **Token storage.** Sessions and refresh tokens in `expo-secure-store` or Keychain, not `AsyncStorage` or plain files.
4. **Deep links and universal links.** Every route reachable by URL is an entry point. Check that deep-linked actions (accept invite, confirm, pay, open a share) re-check auth and do not act without user confirmation. Check auth-callback links for token handling and open redirects.
5. **WebViews.** `originWhitelist={['*']}`, `javaScriptEnabled` with untrusted content, and `onMessage` bridges that trust any page.
6. **Sign-in flows.** OAuth redirect schemes registered by other apps; code exchange with PKCE.
7. **Over-the-air updates.** Who can publish an EAS update to the production channel.

## Search starts

```bash
rg -n "AsyncStorage\.setItem" -g '*.ts' -g '*.tsx'
rg -n "EXPO_PUBLIC_|extra\s*:" app.json app.config.* eas.json
rg -n "Linking\.|useURL|expo-linking|scheme" -g '*.ts' -g '*.tsx' -g app.json
rg -n "WebView|originWhitelist|onMessage" -g '*.tsx'
```

## True positive looks like

`app/(tabs)/pro.tsx:25` hides premium features unless `profile.plan === "pro"`, and `app/api/export/route.ts` serves the premium export to any signed-in user. A free user calls the endpoint directly.

## Common false positive

A client check that mirrors a server check already enforced by RLS or the route. Cite the server check.

## Fix and test

Enforce on the server; move tokens to secure storage; confirm deep-linked actions. Test: call the premium endpoint with a free account's token; assert 403.
