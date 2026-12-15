# Korea Decoded weekly batch tools

- `cs.py "query" ...` — Wikimedia Commons file search (title | size | license | artist | description | thumb url).
- `cat.py "Category name"` — list files in a Commons category.
- `meta.py "File:Name.jpg" ...` — license, artist, description for files.
- `build.py spec.json` — turn drafts + photo specs into `korea-decoded/queue/<date>/post.json`.

Commons rate-limits hard (HTTP 429). All tools send the KoreaDecodedBot User-Agent; space calls 30-60 s apart.
Download images from upload.wikimedia.org (thumb.wikimedia.org is blocked) and look at each one before using it.
