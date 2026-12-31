# Studio starter (text lessons over Interax Work)
1. In Interax: export INTERAX_TOKEN=<long random>, run `python -m interax_work.harness` (port 8765).
2. Here: export the same INTERAX_TOKEN, run `python3 gateway.py`, open http://127.0.0.1:9000
3. Voice (separate, not included here): in interax.toml set
   [turn]
   eot = "smartturn"
   barge_in = "lexicon"
Not included: billing, voice UI, rate limits, HTTPS (set SECURE_COOKIE=1 behind TLS).
The board shows each page's HTML only; live item updates need interax_sdk's renderer.
Test: python3 test_gateway.py
