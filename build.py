"""Usage: python3 build.py data.json out_dir  ->  writes out_dir/index.html from template.html"""
import sys, json, os, html

here = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(sys.argv[1]))
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')  # safe inside <script>
out = os.path.join(sys.argv[2], 'index.html')
tpl = open(os.path.join(here, 'template.html'), encoding='utf-8').read()
assert tpl.count('__DATA__') == 1
m = data['meta']
for k, v in (('__TITLE__', m['title']), ('__PROMPT__', m['prompt']), ('__GAME__', m['game'])):
    tpl = tpl.replace(k, html.escape(v))
open(out, 'w', encoding='utf-8').write(tpl.replace('__DATA__', blob))
print(out, round(os.path.getsize(out) / 1024), 'KB')
