"""Usage: python3 build.py data.json  ->  writes index.html from template.html"""
import sys, json, os

here = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(sys.argv[1]))
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')  # safe inside <script>
tpl = open(os.path.join(here, 'template.html')).read()
assert tpl.count('__DATA__') == 1
open(os.path.join(here, 'index.html'), 'w').write(tpl.replace('__DATA__', blob))
print('index.html', round(os.path.getsize(os.path.join(here, 'index.html')) / 1024), 'KB')
