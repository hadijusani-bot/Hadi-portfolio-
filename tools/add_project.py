#!/usr/bin/env python3
"""Adds one project to the portfolio, behind the right door. Used by Jarvis.

python3 tools/add_project.py --door graphic|video|photo|ui|ai --id slug --title "..." --brand "..."
    --kind self|client --summary "..." --role "..." --deliver "..." --alt "..." [--cat "..."] file [file ...]
It converts the files, edits index.html, and checks the result. It never removes or changes other projects.
"""
import argparse, json, os, re, subprocess, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATS = {'graphic': ['Product & campaign', 'Brand identity', 'Education & results', 'Social', 'Flyers & print'],
        'video': ['Brand films & promos', 'Education & creators', 'Motion graphics', 'Personal edits']}
ap = argparse.ArgumentParser()
for a in ('door', 'id', 'title', 'brand', 'kind', 'summary', 'role', 'deliver', 'alt'): ap.add_argument('--' + a, required=True)
ap.add_argument('--cat', default=''); ap.add_argument('files', nargs='+'); o = ap.parse_args()
def stop(m): sys.exit('NOT ADDED: ' + m)
if o.door not in ('graphic', 'video', 'photo', 'ui', 'ai'): stop('unknown door')
if o.kind not in ('self', 'client'): stop('kind is self or client')
if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,40}', o.id): stop('id: lower-case letters, digits and hyphens')
if o.door in CATS and o.cat not in CATS[o.door]: stop('--cat must be one of: ' + ', '.join(CATS[o.door]))
page = os.path.join(ROOT, 'index.html'); s = open(page, encoding='utf-8').read()
if re.search(r"id:['\"]%s['\"]" % re.escape(o.id), s): stop('that id exists already')
js = lambda x: json.dumps(x, ensure_ascii=False).replace('<', '\\u003c')
img, vid, alt, vt, media = {}, {}, {}, {}, []
for n, f in enumerate(o.files):
    slug = o.id + ('' if len(o.files) == 1 else '-%d' % (n + 1)); ext = f.lower().rsplit('.', 1)[-1]
    if ext in ('png', 'jpg', 'jpeg', 'webp'):
        im = Image.open(f).convert('RGB'); im.thumbnail((1600, 2000), Image.LANCZOS); out = os.path.join(ROOT, 'media/i', slug + '.webp')
        if os.path.exists(out): stop(slug + ' exists already')
        im.save(out, 'WEBP', quality=86, method=6); img[slug] = [im.width, im.height]; alt[slug] = o.alt; media.append('i:' + slug)
    elif ext in ('mp4', 'mov', 'webm', 'm4v'):
        p = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f]))
        v = next(x for x in p['streams'] if x['codec_type'] == 'video'); wide = v['width'] > v['height']
        out = os.path.join(ROOT, 'media/v', slug + '.mp4')
        if os.path.exists(out): stop(slug + ' exists already')
        size = 'scale=1280:-2' if wide else 'scale=720:-2'
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vf', size, '-c:v', 'libx264', '-crf', '24', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out])
        if os.path.getsize(out) > 25e6: os.remove(out); stop('the video is over 25 MB after compression')
        d = float(p['format']['duration']); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(min(1.5, d / 3)), '-i', out, '-frames:v', '1', '-q:v', '4', out[:-3] + 'jpg'])
        vid[slug] = [round(d), 'h' if wide else 'v']; vt[slug] = o.title; media.append('v:' + slug)
    else: stop('file type not supported: ' + ext)
if o.door == 'video' and not vid: stop('the video door needs a video')
if o.door == 'graphic' and not img: stop('the graphic door needs a picture')
def add(name, items):
    global s
    if not items: return
    m = re.search(r'const %s=\{' % name, s)
    if not m: stop('could not find ' + name)
    s = s[:m.end()] + ''.join('%s:%s,' % (js(k), js(v)) for k, v in items.items()) + s[m.end():]
add('IMG', img); add('ALT', alt); add('VID', vid); add('VT', vt)
e = {'id': o.id, 't': o.title, 'b': o.brand, 'k': o.kind, 'd': [o.door], 's': o.summary, 'role': o.role, 'del': [x.strip() for x in o.deliver.split(';') if x.strip()], 'm': media, 'jv': 1}
if o.door in CATS: e['cat'] = {o.door: o.cat}
i = s.index('const P=[\n') + len('const P=[\n'); j = s.index('\n];\nconst PI=', i)
s = s[:j] + ',\n' + js(e) + s[j:]
open(page, 'w', encoding='utf-8').write(s)
t = '/tmp/portfolio-check.mjs'; code = re.findall(r'<script>(.*?)</script>', s, re.S)
open(t, 'w').write('\n'.join('new Function(%s);' % json.dumps(c) for c in code)); subprocess.check_call(['node', t])
print('added', o.id, 'to', o.door, media)
