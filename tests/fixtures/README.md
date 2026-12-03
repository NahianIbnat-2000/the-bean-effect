# Test fixtures

* `real/`: genuine API responses captured during the Phase 1 pilot. Only CC0 Wikimedia pageview data is stored here (permitted by its licence). Each has a `.meta.json` with URL, timestamp and SHA-256.
* Synthetic restricted data is generated inside tests (`tests/conftest.py`) under source id `synthetic`, which the policy registry treats as restricted (30-day retention, no export). No real YouTube, IMDb or other restricted data is used in tests.
