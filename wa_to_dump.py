"""Converts a WhatsApp iOS export (_chat.txt) into the dump format analyze.py reads.

Usage: python3 wa_to_dump.py _chat.txt out.json
WhatsApp exports have no replies or reactions, so two stand-ins are derived:
  r  = the latest message from someone else within 5 min (a "response")
  re = [['😂', n]] where n = distinct people who laughed within 2 min right after it
"""
import re, sys, json, datetime as dt

TZ = 5 * 3600  # export times are Astana local; analyze.py adds TZ back
H = re.compile(r'^\u200e?\[(\d\d)\.(\d\d)\.(\d{4}), (\d{1,2}):(\d\d):(\d\d)\s?([AP]M)\] (.*?): (.*)$')
MEDIA = {'image': 'photo', 'sticker': 'sticker', 'GIF': 'gif', 'video note': 'circle', 'video': 'video', 'document': 'document',
         'audio': 'voice', 'Contact card': 'contact'}
LAUGH = re.compile(r'(хах|ахах|haha|😭|😂|🤣)', re.I)
INV = '\u200e\u202f\u2068\u2069'

lines = open(sys.argv[1], encoding='utf-8').read().replace('\r', '').split('\n')
raw = []
for l in lines:
    m = H.match(l)
    if m:
        d, mo, y, h, mi, s, ap, who, text = m.groups()
        h = int(h) % 12 + (12 if ap == 'PM' else 0)
        ts = int(dt.datetime(int(y), int(mo), int(d), h, int(mi), int(s), tzinfo=dt.timezone.utc).timestamp()) - TZ
        raw.append([ts, who.strip(INV + ' ~').strip(), text])
    elif raw:
        raw[-1][2] += '\n' + l

group = raw[0][1]  # first line is the encryption notice from the group itself
names = {}
users = {}
def uid(name):
    if name not in names:
        names[name] = len(names) + 1
        users[str(names[name])] = [name, '', '']
    return names[name]

msgs = []
titles = 0
for i, (ts, who, text) in enumerate(raw):
    t = text.strip()
    clean = t.lstrip(INV)
    m = dict(id=i + 1, d=ts, u=0, t='', r=0, re=[], md='', se='', a='', at='', au='', pin=0, poll=None, dice=None, f=0, e=0)
    sysmsg = who == group or (t.startswith('\u200e') and not re.search(r'omitted$|^POLL:', clean) and 'deleted' not in clean)
    if sysmsg:
        mt = re.match(r'(.+?) (?:changed the group name to|created the group) [“"](.+)[”"]', clean)
        if mt:
            m.update(u=uid(mt.group(1).strip(INV + ' ~')), a='ChatEditTitle', at=mt.group(2))
        elif ' added ' in clean or 'joined' in clean:
            m.update(a='ChatAddUser')
        elif clean.endswith(' left') or ' removed ' in clean:
            m.update(a='ChatDeleteUser')
        elif 'pinned a message' in clean:
            m.update(a='PinMessage')
        else:
            continue  # encryption notice, icon changes, etc.
        msgs.append(m)
        continue
    m['u'] = uid('alibek' if who == 'You' else who)
    if '<This message was edited>' in clean:
        m['e'] = 1
        clean = clean.replace('<This message was edited>', '').strip()
    if re.fullmatch(r'(This message was deleted\.?|You deleted this message\.?)', clean.strip(INV)):
        m['md'] = 'deleted'
    elif clean.startswith('POLL:'):
        parts = clean.split('\n')
        opts = [re.match(r'\u200e?OPTION: (.*) \((\d+) votes?\)', p) for p in parts[2:]]
        opts = [o for o in opts if o]
        m.update(md='poll', poll=dict(q=parts[1].strip(), a=[o.group(1) for o in opts], v=[int(o.group(2)) for o in opts], tot=sum(int(o.group(2)) for o in opts)))
    else:
        om = re.search(r'\u200e?(image|sticker|GIF|video note|video|document|audio|Contact card) omitted$', clean)
        if om:
            m['md'] = MEDIA[om.group(1)]
            clean = clean[:om.start()].strip()
            if m['md'] == 'document':
                clean = ''  # file names, not chat text
        m['t'] = clean.strip(INV)
    msgs.append(m)

real = [m for m in msgs if not m['a']]
last_by = {}  # stand-in replies: latest message from someone else within 5 min
prev = None
for m in real:
    if prev and prev['u'] != m['u'] and m['d'] - prev['d'] <= 300:
        m['r'] = prev['id']
    prev = m
laughs = {}  # stand-in reactions: distinct people who laughed within 2 min after a message
for i, m in enumerate(real):
    if not LAUGH.search(m['t']):
        continue
    for j in range(i - 1, max(-1, i - 8), -1):
        o = real[j]
        if m['d'] - o['d'] > 120:
            break
        if o['u'] != m['u'] and not LAUGH.search(o['t']):
            laughs.setdefault(o['id'], set()).add(m['u'])
            break
for m in real:
    if m['id'] in laughs:
        m['re'] = [['😂', len(laughs[m['id']])]]

assert real and len(users) >= 2, 'nothing parsed'
json.dump(dict(users=users, chats={}, msgs=msgs, group=group), open(sys.argv[2], 'w'), ensure_ascii=False)
print(len(real), 'messages', len(users), 'senders', sum(1 for m in msgs if m['a'] == 'ChatEditTitle'), 'titles', sum(1 for m in real if m['poll']), 'polls')
