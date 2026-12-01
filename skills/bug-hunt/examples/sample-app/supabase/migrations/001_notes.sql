create table notes (id uuid primary key default gen_random_uuid(), owner_id uuid not null, title text, body text);
alter table notes enable row level security;
create policy notes_owner on notes for all using (owner_id = auth.uid()) with check (owner_id = auth.uid());

create table profiles (id uuid primary key, credits int not null default 0);
alter table profiles enable row level security;
create policy profiles_self on profiles for select using (id = auth.uid());
