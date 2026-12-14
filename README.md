# Klipper Lab

A local workbench for exploring Klipper patterns and testing ideas without touching a printer. See [the spec](SPEC.md).

This starter implements the simulated filament-change CLI with a fictional
Magpie/AFC profile. **Mining is not implemented.** Draft construction and the
web interface are also planned.

The planned mining input is a read-only [local JSON export](docs/source-export.md)
that you supply. The example uses invented text and the repository ships
without a scraper or printer configs.

```sh
python3 bench.py
python3 bench.py --jam --json
python3 -m unittest -v
```

A simulated jam produces a valid trace and exits 2. A completed run exits 0.
