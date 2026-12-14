# Klipper Lab

A local workbench for mining Klipper patterns, drafting config changes and testing them without touching a printer. See [the spec](SPEC.md).

This starter implements the simulated filament-change CLI only. It uses a fictional Magpie/AFC profile and does not parse or execute real Klipper macros. Index ingestion, construction and the web/Three.js interface are not implemented.

```sh
python3 bench.py
python3 bench.py --jam --json
python3 -m unittest -v
```

A simulated jam produces a valid trace and exits 2; a completed run exits 0.
