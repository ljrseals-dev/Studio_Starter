# Third-party license provenance

## Interax Work runtime API

- Project: Open-Interaction-Lab/Interax
- Repository: https://github.com/Open-Interaction-Lab/Interax
- Pinned source commit: `905e1b61b9755439c98855ca504acc2728f3ee9a`
- Source path: `LICENSE`
- Local copy: `licenses/INTERAX-LICENSE`
- Retrieval: `bash scripts/fetch_licenses.sh`

The gateway consumes the Interax Work HTTP API; it does not vendor Interax
runtime code, the OpenAI Agents SDK, VoiceMem, model weights, or VoxTurn.
Consequently, no OpenAI Agents SDK or VoiceMem license files are copied into
this repository as part of this gateway integration.

## Apple Cider evidence API reference (not vendored)

- Project: ljrseals-dev/apple-cider
- Repository: https://github.com/ljrseals-dev/apple-cider
- Pinned source commit: `5a613ad596a0fb662323187a93a638e64ca7d3ab`
- Referenced source path: `evidence/store.py`
- License: Apache-2.0 (the Apple Cider checkout retains its own license)
- The Studio bridge loads this file only from the verified clean checkout; no
  Apple Cider source code is copied into Studio_Starter.
