# Edge TTS Voice Directory

A static web page for auditioning every neural voice available in
[`edge-tts`](https://github.com/rany2/edge-tts). Each voice speaks a localized
introduction in its own language.

## Contents

- `generate.py` — fetches every voice from `edge-tts`, synthesizes a localized
  sample into `audio/`, and writes `voices.json` and `voices-data.js`.
- `index.html`, `app.js`, `styles.css` — the browser UI: search and filter by
  language, locale, gender, personality or multilingual support, then play
  voices with a persistent player and auto-advance.
- `voices.json` / `voices-data.js` — voice metadata (the `.js` copy is what
  the page loads, so it works from `file://`).
- `audio/` — generated MP3 samples (git-ignored).

## Usage

Regenerate the samples (requires Python 3.10+ and `uv`):

```bash
uv run generate.py
```

Then open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8000
```

### Screenshot

![](assets/image.png)
