# Models

This folder is intentionally empty in the repository.

Both AI models used by this project are downloaded automatically at
runtime, not stored in the repo (they're multi-GB, which doesn't
belong in git):

- **Ollama (qwen2.5-coder:7b)** — pulled via `ollama pull qwen2.5-coder:7b`,
  managed by Ollama's own local storage.
- **SD-Turbo** — downloaded automatically the first time
  `src/generate_alert.py` runs, cached via Hugging Face's cache system.

See the "Installation & Usage" section in the main README.md for setup steps.
