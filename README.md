# OpenAI Status Watcher (Tiny)

Watches the OpenAI Status Page Atom feed and prints new incident updates to the console.

Why this is efficient: it uses conditional HTTP requests (ETag / If-Modified-Since). When nothing changes, the server responds `304 Not Modified` and no body is downloaded.

## Run

Watch (prints only new updates after startup):

```bash
python3 watch_openai_status.py
```

Replay the current feed (prints latest items and exits):

```bash
python3 watch_openai_status.py --replay --limit 10
```

Options:

```bash
python3 watch_openai_status.py --interval 30
python3 watch_openai_status.py --verbose
python3 watch_openai_status.py --url https://status.openai.com/history.atom
```

## Output

Example:

```
[2026-02-18 16:40:22.657Z] Product: Video generation
Status: Status: Resolved All impacted services have now fully recovered. Affected components Video generation (Operational)
```
