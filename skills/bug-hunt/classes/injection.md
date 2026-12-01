# Class: injection

Untrusted data interpreted as code or as a path: SQL, shell, file paths, templates, HTML, and deserialization.

## Check

1. **SQL.** Queries built by string formatting (`f"...{x}"`, template literals, `+`), `.raw()`, `$queryRawUnsafe`, `sql.raw`, or dynamic identifiers (column or table names from input). Parameterized values are safe; identifiers need an allow-list. Postgres functions called by `.rpc()` that build `EXECUTE format(...)` with `%s` instead of `%I`/`%L`.
2. **Shell.** `shell=True`, `os.system`, `exec`/`execSync` with interpolated strings. Argument arrays are safe from shell parsing but not from option injection: a value starting with `-` becomes a flag (`git`, `curl`, `tar`). Put `--` before positional arguments.
3. **Paths.** A path joined from input without normalising and checking it stays under the base directory (`..`, absolute paths, symlinks). Archive extraction without a member-path check (zip slip).
4. **HTML and templates.** `dangerouslySetInnerHTML`, `innerHTML`, `| safe`, `mark_safe`, Markdown rendered to HTML without sanitising. Server templates built from user strings.
5. **Deserialization.** `pickle`, `yaml.load` without `SafeLoader`, `marshal`, Node `eval`-based parsers on untrusted input.
6. **Regex.** User-supplied patterns, or catastrophic patterns on user input on a hot path (ReDoS). Report only on a path that matters (auth, payments, a paid call).

## Search starts

```bash
rg -n "execute\(\s*f['\"]|\.raw\(|queryRawUnsafe|sql\.raw|EXECUTE format" 
rg -n "shell\s*=\s*True|os\.system|child_process|execSync|subprocess\.(run|Popen|call|check_output)"
rg -n "dangerouslySetInnerHTML|innerHTML\s*=|\|\s*safe|mark_safe|marked\(|markdown\("
rg -n "pickle\.loads?|yaml\.load\(|extractall\(|zipfile|tarfile"
```

## True positive looks like

`scanner/git.py:88` runs `subprocess.run(["git", "clone", url, dest])` where `url` comes from a CLI argument or an API payload. A value like `--upload-pack=touch /tmp/x` executes a command. Fix: validate the scheme and pass `--` before the URL.

## Common false positive

`subprocess.run([...])` with a fixed command and arguments that come only from code constants or the repo's own config.

## Fix and test

Parameterize, allow-list, or normalise and contain. Test: feed the attack string (`'; drop table`, `../../etc/passwd`, `--option`, `<img onerror>`) and assert it is rejected or rendered inert.
