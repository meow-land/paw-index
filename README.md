# paw-index

Minimal package index for [`paw`](https://github.com/meow-land/meowL).

Packages are sharded by the first two characters of their name (`_/` for single-character names):

```text
paw-index/
  _/a.toml
  li/libc.toml
  mw/mwlz.toml
```

## Adding a package

Open a PR adding `<xx>/<name>.toml`:

```toml
[package]
name = "mwlz"
git = "https://github.com/meow-land/mwlz"
branch = "meowl" # optional
description = "L1-resident dictionary block compressor"

[versions]
"0.2.0" = { rev = "8de68bd6ca07e35df73467eba16ea6335472a92d" }
```

After registration, push semver tags (`v0.2.1`, `v0.3.0`, ...) in your repository. The sync workflow indexes new tags and pins their commit SHA under `[versions]` automatically — no PR needed per release.

## Notes

- Version entries use inline tables so metadata can grow (`yanked = true`, `min_meowl = "0.1.0"`, etc.) without breaking older `paw` clients.
- `yanked = true` tells `paw` not to pick that version for `"*"` / `"latest"` resolution while keeping existing pinned builds working.
- Published `rev` SHAs are never overwritten by tag sync.
