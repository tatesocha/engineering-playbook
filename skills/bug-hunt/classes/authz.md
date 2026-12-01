# Class: authz

Broken access control: a caller reads or changes something that belongs to someone else, or does something their role should not allow. The most common real finding in multi-user apps.

## Check

1. **Every object lookup is scoped to the caller.** `where id = :id` alone is the bug; `where id = :id and owner_id = :caller` (or a tenant join) is the fix. Check reads, updates, deletes, and list endpoints with filters.
2. **Supabase RLS.** Every table in an exposed schema has RLS enabled and a policy per operation. `using (true)` or `with check (true)` on user data is a finding. A missing `with check` lets a user write rows they cannot read back, or reassign `owner_id`.
3. **Service-role clients.** A client built with the service-role key bypasses RLS. Every query it runs must filter by the caller's id taken from a verified session, never from the request body.
4. **`security definer` functions.** They run as the owner. Check `set search_path`, and that the function checks `auth.uid()` itself.
5. **Next.js server actions and route handlers.** A `"use server"` function is a public POST endpoint. Auth must be checked inside it, not only in the page that renders the form. Middleware matchers that skip `/api`, `/_next`, or a route group leave handlers unguarded.
6. **Mass assignment.** Spreading a request body into an insert or update (`...body`, `**data`) lets a caller set `role`, `owner_id`, `plan`, `is_admin`, `org_id`.
7. **Role checks.** Read the role from the server-side session or a database row, never from a client claim, a header, or a query parameter.
8. **Edge and Pages functions.** Each one does its own auth. There is no framework middleware in front of it unless the code adds one.

## Search starts

```bash
rg -n "service_role|SERVICE_ROLE" --glob '!*.lock'
rg -n -i "enable row level security|create policy|using \(true\)|with check \(true\)|security definer" -g '*.sql'
rg -n "^\s*['\"]use server['\"]" -g '*.ts' -g '*.tsx'
rg -n "\.\.\.(req\.)?body|\*\*(request\.)?(json|data)" -g '*.ts' -g '*.js' -g '*.py'
rg -n "matcher" middleware.* src/middleware.*
```

## True positive looks like

`app/api/projects/[id]/route.ts:14` loads `projects` by `params.id` with the service-role client and returns it; nothing compares `project.owner_id` to the session user. Any signed-in user reads any project.

## Common false positive

The query has no owner filter but runs with the user's own Supabase client, and an RLS policy (`using (owner_id = auth.uid())`) scopes it. Cite the policy and kill the candidate.

## Fix and test

Scope the query, or move it to the user-scoped client so RLS applies. Test: create two users, have user B request user A's object, assert 404 or 403.
