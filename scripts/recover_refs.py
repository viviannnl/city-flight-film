"""Pull the pictures the user pasted in an earlier Claude Code session back out of its transcript.
  python3 recover_refs.py <transcript.jsonl> <out_dir>
Transcripts live in ~/.claude/projects/<project-slug>/<session-id>.jsonl. Prints, for each user message with pictures,
its time, which files it produced and the start of its text, so you can tell which picture was the reference for what."""
import json, base64, sys, os
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); n = 0
for li, line in enumerate(open(src)):
    try: d = json.loads(line)
    except Exception: continue
    c = d.get('message', {}).get('content') if d.get('type') == 'user' else None
    if not isinstance(c, list) or any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in c): continue
    imgs = [b for b in c if isinstance(b, dict) and b.get('type') == 'image' and b['source'].get('type') == 'base64']
    if not imgs: continue
    first = n
    for b in imgs:
        open(os.path.join(out, f"u{n:03d}.{b['source']['media_type'].split('/')[1]}"), 'wb').write(base64.b64decode(b['source']['data'])); n += 1
    txt = ' '.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') == 'text')
    print(d.get('timestamp', '')[:19], f"u{first:03d}..u{n - 1:03d}", '|', txt[:240].replace('\n', ' '))
