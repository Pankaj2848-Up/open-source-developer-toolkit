# Examples

Sample inputs for trying each module. They deliberately contain problems.
All values are fake placeholders.

| Folder | Try |
|---|---|
| `csv/` | `odtk csv check examples/csv/customers.csv` — `customers.cleaned.csv` is the output of `odtk csv clean ... --dedupe --normalize-headers` |
| `json/` | `odtk json check examples/json/broken.json` and `examples/json/config.json` |
| `env/` | `odtk env check examples/env/app.env` (compared with `app.env.example` automatically) |
| `markdown/` | `odtk md check examples/markdown` — contains one missing file and one missing anchor on purpose |
