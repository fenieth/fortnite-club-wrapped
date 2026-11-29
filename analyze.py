"""Builds data.json for the Wrapped page from a Telegram history dump.

Usage: python3 analyze.py <dump.json> <out.json> <chat-config.json>
Works for Telegram dumps and for WhatsApp exports converted by wa_to_dump.py.
The dump itself (raw chat) is never committed; only the aggregated output is.
"""
import json, re, sys, collections, statistics, datetime as dt, random

TZ = 5 * 3600  # Astana
src, out, cfg_path = sys.argv[1], sys.argv[2], sys.argv[3]
CFG = json.load(open(cfg_path, encoding='utf-8'))
WA = CFG.get('kind') == 'whatsapp'
D = json.load(open(src))
U = D['users']
for x in U.values():  # optional display-name overrides from the chat config
    x[0] = CFG.get('names', {}).get(x[0], x[0])
ALL = sorted(D['msgs'], key=lambda m: m['id'])
R = [m for m in ALL if not m['a']]
byid = {m['id']: m for m in ALL}


def nm(u):
    x = U.get(str(u))
    return ((x[0] + ' ' + x[1]).strip('\u3164 ') or x[2]) if x else 'Deleted'


def has_text(m): return len(re.sub(r'@\w+|\s', '', m['t'])) >= 3


def loc(d): return dt.datetime.fromtimestamp(d + TZ, dt.timezone.utc)
def day(d): return loc(d).strftime('%Y-%m-%d')
def mon(d): return loc(d).strftime('%Y-%m')
def hr(d): return loc(d).hour
def reacts(m): return sum(c for _, c in m['re'])
def short(t, n=140):
    t = re.sub(r'@\w+', '@…', re.sub(r'\s+', ' ', t)).strip()  # public page: no @handles
    return t if len(t) <= n else t[:n - 1] + '…'


SW = re.compile(r'(?:^|[^\wа-яё])((?:хуй|хуе|хуё|хуя|пизд|еба|ебу|ебл|ёб|еби|бля|сук[аи]|нахуй|наху|мудак|долбо|далбаеб|гандон|шлюх|fuck|shit|bitch|сиктир|сігі)[\wа-яё]*)', re.I)
LAUGH = re.compile(r'(хах|ахах|haha|😭|😂|🤣)', re.I)
KZ_LET = re.compile(r'[әғқңөұүһі]', re.I)
KZ_WORDS = re.compile(r'\b(мен|сен|жок|жоқ|бар|керек|емес|деп|гой|ғой|калай|қалай|ким|кім|бырак|бірақ|маган|маған|онда|осы|екен|болды|ертен|ертең|неге|саган|бизде|келем)\b', re.I)
LAT = re.compile(r'[a-z]', re.I)
CYR = re.compile(r'[а-яё]', re.I)
WORD = re.compile(r'[a-zа-яёәғқңөұүһі]+', re.I)
STOP = set('''меня если тебя будет есть просто надо тоже типа когда тебе было только можно типо вроде потом норм него вообще чтобы тогда какой после
сегодня через почему кажется может завтра даже буду кого прям нету короче сколько дома сказал this will your that what have with just like they there from
about would think know dont мне это как что все так там уже еще ещё тут его она они нас вас был была были мы вы он ты да нет не ну и в на с к по за из от до
для но а или же бы ли то вот эт чем тем где кто ща щас хз ок нормально ваще какие какая такой такая этот эта этого чего ничего нужно очень много мало пока
the and you for are not our all here time date please link new students join club https com мен сен деп сол бар жок про без ему раз мой такое ладно время
который ток один нам могу день давай всех думал сразу больше сам делать лучше будто потому пошел теперь понял написал либо чуть первый нельзя знаю всегда
будут вам сделал скоро вышел писал ним хочу себе чтоб точно туда иди быть тот них всем писать пришел куда того приду будем значит будешь хотя чел под знаешь
забыл сейчас хочешь самый здесь каждый тож должен стоит год назад твой всего именно место раньше которые думаю дали ушел хотел чет минут час часа примерно
онда осы маган емес керек ким бос ема мал екен болды ертен келем неге бизде саган гой ғой калай мынау болад жай деген enди енди саган'''.split())
COURSES = {
    'Калк (Calculus)': r'калк|calc', 'Физика': r'\bфиз|physics', 'ХСТ (History)': r'\bхст|\bhst', 'Казахский': r'\bказ\b|казахск',
    'Английский / EAP': r'\bенг\b|английск|\beap\b|\bеап', 'ВКС / АСК': r'\bвкс|\bаск\b', 'Эссе & Turnitin': r'эссе|турнитин|turnitin|имрад',
    'Лабки': r'лабк|\bлаб\b', 'Программирование': r'\bпрог|python|питон|\bcsci', 'Химия / Био': r'хими|\bбио\b|chem'}
PANIC = {'Мидки': r'мидк|мидтерм|midterm', 'Файналы': r'файнал|final', 'Экзамены': r'экзам|exam', 'GPA': r'\bгпа|\bgpa',
         'Квизы': r'квиз|quiz', 'Дедлайны': r'дедлайн|deadline', 'Курв': r'\bкерв|\bcurve'}
CAMPUS = {'Уник': r'\bуник', 'Блоки': r'\bблок', 'Атриум': r'атриум|atrium', 'Библиотека': r'библ|library|либра',
          'Столовка / кафе': r'столов|кафешк|canteen|\bкафе', 'Общага': r'общаг|dorm', 'Спортзал': r'спортзал|\bgym|\bзал\b',
          'Hall / Ballroom': r'\bhall\b|ballroom', 'Дом': r'\bдомой\b|\bдома\b'}
GAGS = {'джиги': r'джиги', 'Канат': r'канат', 'Рахим': r'рахим', 'сесе': r'\bсесе', 'вымя': r'вымя|вымени', 'калк': r'калк',
        'Хамза': r'хамз', 'Галым': r'галым', 'нуко': r'нуко', 'фортнайт': r'фортнайт|fortnite', 'уник': r'\bуник', 'кайф': r'\bкайф'}
GAGS = CFG.get('gags', GAGS)
GAMES = {'Фортнайт': r'фортнайт|fortnite', 'Майн': r'\bмайн\b|minecraft|майнкрафт', 'Дота': r'\bдот[аеуы]|dota', 'Клеш': r'клеш|clash',
         'CS2': r'\bкс2|cs2|\bксго', 'GTA': r'\bгта|\bgta', 'Шахматы': r'шахмат|chess', 'Аэрохоккей': r'аэрохоккей'}

HANDLES = {x[2].lower() for x in U.values() if x[2]} | {'zangarm', 'apnup', 'almasakhmet', 'adnalifad', 'kanmeister', 'shaaaachi', 'fenieth', 'selancheg', 'icandoallthings', 'zhanikmw', 'rodnoivoi', 'etoktoguy', 'hyperio'}
for m in R:
    m['sw'] = len(SW.findall(m['t']))
    m['rx'] = reacts(m)

members = [u for u, _ in collections.Counter(m['u'] for m in R).most_common()]
total = len(R)
replied_ids = collections.Counter(m['r'] for m in R if m['r'])
first_d, last_d = R[0]['d'], R[-1]['d']

# ---------------- per person ----------------
P = {}
all_words = collections.Counter()
for u in members:
    P[u] = dict(n=0, h=[0] * 24, wd=[0] * 7, days=set(), chars=0, textn=0, q=0, sw=0, night=0, morn=0, st=0, ci=0, vo=0, ph=0, gif=0,
                laugh=0, ed=0, fw=0, reacts=0, repTo=collections.Counter(), repGot=0, delays=[], long='', words=collections.Counter(),
                stk=collections.Counter(), ignored=0, dele=0, months=collections.Counter(), last='', kz=0)
for m in R:
    p = P[m['u']]; L = loc(m['d'])
    p['n'] += 1; p['h'][L.hour] += 1; p['wd'][L.weekday()] += 1; p['days'].add(day(m['d'])); p['months'][mon(m['d'])] += 1
    if m['t']:
        p['chars'] += len(m['t']); p['textn'] += 1; p['last'] = m['t']
    if '?' in m['t']: p['q'] += 1
    p['sw'] += m['sw']
    if L.hour < 5: p['night'] += 1
    if 5 <= L.hour < 9: p['morn'] += 1
    md = m['md']
    if md == 'sticker':
        p['st'] += 1
        if m['se']: p['stk'][m['se']] += 1
    p['ci'] += md == 'circle'; p['vo'] += md == 'voice'; p['ph'] += md == 'photo'; p['gif'] += md == 'gif'
    if LAUGH.search(m['t']): p['laugh'] += 1
    if KZ_LET.search(m['t']) or KZ_WORDS.search(m['t']): p['kz'] += 1
    p['dele'] += md == 'deleted'
    p['ed'] += bool(m['e']); p['fw'] += bool(m['f']); p['reacts'] += m['rx']
    if not m['f'] and 'http' not in m['t'] and len(m['t']) > len(p['long']): p['long'] = m['t']
    if not m['f']:
        for w in WORD.findall(re.sub(r'@\w+', ' ', m['t'].lower())):
            if len(w) >= 4 and w not in STOP and w not in HANDLES: p['words'][w] += 1; all_words[w] += 1
    if m['rx'] == 0 and m['id'] not in replied_ids: p['ignored'] += 1
    if m['r'] and m['r'] in byid:
        o = byid[m['r']]
        if o['u'] != m['u'] and o['u'] in P:
            p['repTo'][o['u']] += 1; P[o['u']]['repGot'] += 1
            dl = m['d'] - o['d']
            if 0 <= dl < 86400: p['delays'].append(dl)


def streak(days):
    a = sorted(days); best = cur = 1 if a else 0
    for x, y in zip(a, a[1:]):
        cur = cur + 1 if (dt.date.fromisoformat(y) - dt.date.fromisoformat(x)).days == 1 else 1
        best = max(best, cur)
    return best


people = []
for i, u in enumerate(members):
    p = P[u]
    sig = sorted(((w, c, c / all_words[w] * (c ** .5)) for w, c in p['words'].items() if c >= 4), key=lambda x: -x[2])[:4]
    people.append(dict(
        name=nm(u), n=p['n'], rank=i + 1, h=p['h'], wd=p['wd'], days=len(p['days']), streak=streak(p['days']),
        avgLen=round(p['chars'] / max(1, p['textn'])), q=p['q'], sw=p['sw'], night=p['night'], morn=p['morn'], st=p['st'], ci=p['ci'],
        vo=p['vo'], ph=p['ph'], dele=p['dele'], gif=p['gif'], laugh=p['laugh'], ed=p['ed'], fw=p['fw'], kz=p['kz'], reacts=p['reacts'], repGot=p['repGot'],
        medReply=round(statistics.median(p['delays'])) if p['delays'] else None, ignored=p['ignored'],
        buddies=[[nm(k), v] for k, v in p['repTo'].most_common(3)],
        long=short(p['long'], 160), longLen=len(p['long']), first=day(min(m['d'] for m in R if m['u'] == u)),
        last=day(max(m['d'] for m in R if m['u'] == u)), lastWords=short(p['last'], 120),
        sig=[w for w, _, _ in sig], top=[w for w, _ in p['words'].most_common(5)],
        stk=p['stk'].most_common(1)[0][0] if p['stk'] else '', months=dict(p['months'])))
UID = {u: i for i, u in enumerate(members)}

# ---------------- overview ----------------
months = sorted({mon(m['d']) for m in R})
mcount = collections.Counter(mon(m['d']) for m in R)
sw_month = {k: [0, 0] for k in months}
for m in R: sw_month[mon(m['d'])][0] += m['sw']; sw_month[mon(m['d'])][1] += 1

SEMS = [("Fall '25", '2025-08', '2025-12'), ("Spring '26", '2026-01', '2026-05'), ("Summer '26", '2026-06', '2026-07'), ("Fall '26", '2026-08', '2026-11')]
semesters = []
for name, a, b in SEMS:
    xs = [m for m in R if a <= mon(m['d']) <= b]
    if not xs: continue
    span = (xs[-1]['d'] - xs[0]['d']) / 86400 + 1
    semesters.append(dict(name=name, n=len(xs), perDay=round(len(xs) / span), sw=round(100 * sum(m['sw'] > 0 for m in xs) / len(xs), 1),
                          night=round(100 * sum(hr(m['d']) < 5 for m in xs) / len(xs), 1), laugh=round(100 * sum(bool(LAUGH.search(m['t'])) for m in xs) / len(xs), 1),
                          top=nm(collections.Counter(m['u'] for m in xs).most_common(1)[0][0])))

per_min = collections.Counter(m['d'] // 60 for m in R if m['t'] and not m['md'])  # typed messages only, not photo dumps
fm, fc = per_min.most_common(1)[0]
fire_top = collections.Counter(nm(m['u']) for m in R if m['d'] // 60 == fm and m['t'] and not m['md']).most_common(3)
gap = max(((b['d'] - a['d'], a, b) for a, b in zip(R, R[1:])), key=lambda x: x[0])
edits = [(m['e'] - m['d'], m) for m in R if m['e'] and m['e'] > m['d'] + 1 and has_text(m)]  # WhatsApp has no edit times
eg, em = max(edits, key=lambda x: x[0]) if edits else (0, None)

qs = collections.Counter(re.sub(r'[^\wа-яёәғқңөұүһі ]', '', m['t'].lower()).strip() for m in R if '?' in m['t'] and 4 <= len(m['t']) <= 40)
dejavu = [[q + '?', c] for q, c in qs.most_common(12) if len(q) >= 3][:6]


def count_map(rx_map, xs=R):
    res = []
    for k, rx in rx_map.items():
        r = re.compile(rx, re.I)
        hits = [m for m in xs if r.search(m['t'])]
        if not hits: continue
        who = collections.Counter(nm(m['u']) for m in hits).most_common(1)[0]
        good = [m for m in hits if 15 <= len(m['t']) <= 120 and not m['f'] and 'http' not in m['t']]
        q = max(good, key=lambda m: (m['rx'], -abs(len(m['t']) - 60))) if good else None
        res.append(dict(k=k, n=len(hits), who=who[0], whoN=who[1], q=short(q['t'], 120) if q else '', qBy=nm(q['u']) if q else ''))
    return sorted(res, key=lambda x: -x['n'])


lang = collections.Counter()
for m in R:
    t = m['t']
    if not t: continue
    if KZ_LET.search(t) or KZ_WORDS.search(t): lang['Қазақша'] += 1
    elif len(LAT.findall(t)) > len(CYR.findall(t)): lang['English'] += 1
    else: lang['Русский'] += 1
media = collections.Counter(m['md'] for m in R if m['md'])
react_tot = collections.Counter()
for m in R:
    for e, c in m['re']: react_tot[e] += c
VOW = set('aeiouyаеёиоуыэюяәөұүі')
def smashy(w):
    w = w.lower()
    return not re.fullmatch(r'[ах]+|[ha]+', w) and len(set(w)) >= 4 and sum(c in VOW for c in w) / len(w) < .2
smash_m = max(((w, m) for m in R if 'http' not in m['t'] for w in WORD.findall(m['t']) if len(w) >= 8 and smashy(w)), key=lambda x: len(x[0]), default=('', None))
smash = [smash_m[0], nm(smash_m[1]['u']) if smash_m[1] else '', day(smash_m[1]['d']) if smash_m[1] else '']
laughs = [(len(w), m) for m in R for w in re.findall(r'[ахАХ]{8,}|[haHA]{8,}', m['t'])]
lh, lm = max(laughs, key=lambda x: x[0])

# forecast: linear fit of swear share over months with >=500 msgs
pts = [(i, 100 * v[0] / v[1]) for i, (k, v) in enumerate(sw_month.items()) if v[1] >= 500]
xs_, ys_ = zip(*pts); mx, my = statistics.mean(xs_), statistics.mean(ys_)
slope = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x in xs_)
forecast_sw = round(my + slope * (len(months) - 1 + 12 - mx), 1)

# ---------------- time & social ----------------
hours = [0] * 24; wd = [0] * 7
for m in R: hours[hr(m['d'])] += 1; wd[loc(m['d']).weekday()] += 1
dcount = collections.Counter(day(m['d']) for m in R)
busiest = [[d, c, nm(collections.Counter(m['u'] for m in R if day(m['d']) == d).most_common(1)[0][0])] for d, c in dcount.most_common(6)]
topic_month = {k: [sum(1 for m in R if mon(m['d']) == mo and re.search(rx, m['t'], re.I)) for mo in months]
               for k, rx in [('калк', COURSES['Калк (Calculus)']), ('мидки/файналы', PANIC['Мидки'] + '|' + PANIC['Файналы'] + '|' + PANIC['Экзамены'])]}
pairs = collections.Counter()
for u in members:
    for v, c in P[u]['repTo'].items(): pairs[tuple(sorted((nm(u), nm(v))))] += c
bffs = [[a, b, c] for (a, b), c in pairs.most_common(8)]

# ---------------- monthly / leagues ----------------
monthly = {mo: [[nm(u), c] for u, c in collections.Counter(m['u'] for m in R if mon(m['d']) == mo).most_common(10)] for mo in months}
busy_months = [mo for mo in months if mcount[mo] >= 50]
regulars = sorted(([p['name'], sum(1 for mo in busy_months if p['months'].get(mo)), len(busy_months)] for p in people), key=lambda x: -x[1])[:8]
y1, y2 = months[:max(1, len(months) // 3)], months[-max(1, len(months) // 3):]
t1 = sum(mcount[mo] for mo in y1); t2 = sum(mcount[mo] for mo in y2)
improved = sorted(([p['name'], round(100 * sum(p['months'].get(mo, 0) for mo in y1) / t1, 1), round(100 * sum(p['months'].get(mo, 0) for mo in y2) / t2, 1)]
                   for p in people if p['n'] >= 100), key=lambda x: x[1] - x[2])[:6]
cut = day(last_d - 60 * 86400)
retired = [[p['name'], p['n'], p['last'], p['lastWords']] for p in people if p['n'] >= 20 and p['last'] < cut]
wall = sorted(([p['name'], round(100 * p['ignored'] / p['n'], 1), p['n']] for p in people if p['n'] >= 100), key=lambda x: -x[1])[:8]
deb = collections.Counter()
for m in R:
    if m['r'] in byid:
        o = byid[m['r']]
        if o['u'] != m['u'] and o['r'] in byid and byid[o['r']]['u'] == m['u'] and m['d'] - o['d'] < 180:
            deb[tuple(sorted((nm(m['u']), nm(o['u']))))] += 1
debates = [[a, b, c] for (a, b), c in deb.most_common(6)]
ratio = []
for m in R:
    if m['r'] in byid and m['t'] and m['rx'] >= 2:
        o = byid[m['r']]
        if o['u'] != m['u'] and m['rx'] > o.get('rx', 0) + 1:
            ratio.append([m['rx'] - o.get('rx', 0), nm(o['u']), short(o['t'] or '[' + o['md'] + ']', 80), o.get('rx', 0), nm(m['u']), short(m['t'], 80), m['rx']])
ratio = sorted(ratio, key=lambda x: -x[0])[:6]

# ---------------- lore ----------------
random.seed(29)
pool = [m for m in R if 25 <= len(m['t']) <= 150 and not m['f'] and 'http' not in m['t'] and '@' not in m['t'] and P[m['u']]['n'] >= 200]
pool.sort(key=lambda m: -m['rx'])
quiz = [[short(m['t'], 150), UID[m['u']]] for m in pool[:60] + random.sample(pool[60:], min(140, len(pool) - 60))]
quiz_people = sorted({q[1] for q in quiz})

chron = []
for mo in months:
    xs = [m for m in ALL if mon(m['d']) == mo]
    rs = [m for m in xs if not m['a']]
    if not rs: continue
    top = collections.Counter(m['u'] for m in rs).most_common(1)[0]
    best = max((m for m in rs if len(m['t']) >= 4 and not m['f']), key=lambda m: m['rx'], default=None)
    ev = [f"Чат переименован в «{m['at']}» ({nm(m['u'])})" for m in xs if m['a'] == 'ChatEditTitle']
    ev += [f"Опрос от {nm(m['u'])}: «{short(m['poll']['q'], 60)}»" for m in rs if m['poll']]
    adds = sum(m['a'] in ('ChatAddUser', 'ChatJoinedByLink') for m in xs); dels = sum(m['a'] == 'ChatDeleteUser' for m in xs)
    if adds or dels: ev.append(f"+{adds} зашли, −{dels} вышли")
    peak = collections.Counter(day(m['d']) for m in rs).most_common(1)[0]
    chron.append(dict(m=mo, n=len(rs), top=nm(top[0]), topN=top[1], peak=peak, sw=round(100 * sum(m['sw'] > 0 for m in rs) / len(rs), 1),
                      best=[short(best['t'], 110), nm(best['u']), best['rx']] if best and best['rx'] else None, ev=ev[:4]))
titles = [[day(m['d']), nm(m['u']), m['at']] for m in ALL if m['a'] == 'ChatEditTitle']

root = {}
def find_root(m):
    seen = 0
    while m['r'] in byid and seen < 500: m = byid[m['r']]; seen += 1
    return m
threads = collections.defaultdict(list)
for m in R:
    if m['r']: threads[find_root(m)['id']].append(m)
deep = [] if WA else sorted(threads.items(), key=lambda kv: -len(kv[1]))[:6]  # stand-in replies chain everything
deep = [[len(v) + 1, len({m['u'] for m in v} | {byid[k]['u']}), nm(byid[k]['u']), short(byid[k]['t'] or '[' + byid[k]['md'] + ']', 90), day(byid[k]['d'])] for k, v in deep]

# ---------------- polls / pins / msgs ----------------
polls = [dict(d=day(m['d']), by=nm(m['u']), q=m['poll']['q'], a=[[a, v] for a, v in zip(m['poll']['a'], m['poll']['v'] or [None] * len(m['poll']['a']))], tot=m['poll']['tot'])
         for m in R if m['poll']]
fwd = collections.Counter(D['chats'].get(str(m['f'])) or (nm(m['f']) if str(m['f']) in U else 'Hidden sender') for m in R if m['f'])
domains = collections.Counter(re.sub(r'^(www\.|m\.)', '', x).replace('vm.tiktok', 'tiktok').replace('vt.tiktok', 'tiktok').replace('youtu.be', 'youtube.com')
                              for m in R for x in re.findall(r'https?://([^/\s]+)', m['t']))
pins = [[day(p['d']), nm(byid[p['pin']]['u']) if p['pin'] in byid else '?',
         short(byid[p['pin']]['t'] or '[' + byid[p['pin']]['md'] + ']', 110) if p['pin'] in byid else '[deleted]', nm(p['u'])] for p in ALL if p['a'] == 'PinMessage' and p['pin'] in byid]
beloved = [[m['rx'], nm(m['u']), short(m['t'] or '[' + m['md'] + ']', 110), day(m['d'])] for m in sorted((m for m in R if has_text(m) or m['md']), key=lambda m: -m['rx'])[:8]]
SAD = {'😭', '👎', '🤡', '💩', '😢', '🤮', '💔', '🥴'}
tragic = sorted(([sum(c for e, c in m['re'] if e in SAD), nm(m['u']), short(m['t'] or '[' + m['md'] + ']', 110), day(m['d']),
                  ''.join(e for e, c in m['re'] if e in SAD)] for m in R if has_text(m) or m['md']), key=lambda x: -x[0])
tragic = [t for t in tragic if t[0] > 0][:6]

# ---------------- dive game prompts ----------------
def ans(counter, k=40, minc=2):
    return [[w, c] for w, c in counter.most_common(k) if c >= minc]


game = [
    dict(q='Назови участника чата (по имени)', a=[[p['name'], p['n']] for p in people]),
    dict(q='Мат, который чат пишет чаще всего', a=ans(collections.Counter(w.lower() for m in R for w in SW.findall(m['t'])), 50)),
    dict(q='Реакция-эмодзи, которую ставили в чате', a=ans(collections.Counter({k: v for k, v in react_tot.items() if k != 'custom'}), 30, 1)),
    dict(q='Как раньше назывался этот чат?', a=[[t[2], 1] for t in titles]),
    dict(q='Предмет, на который жалуется чат', a=[[c['k'], c['n']] for c in count_map(COURSES)]),
    dict(q='Мем или слово-локалка чата', a=[[g['k'], g['n']] for g in count_map(GAGS)]),
    dict(q='Игра, которую обсуждали в чате', a=[[g['k'], g['n']] for g in count_map(GAMES)]),
] + [dict(q=f'Слово, которое любит писать {p["name"]}', a=[[w, c] for w, c in P[members[i]]['words'].most_common(40) if c >= 3]) for i, p in enumerate(people[:7])]

data = dict(
    g=dict(total=total, members=len(people), from_=day(first_d), to=day(last_d), activeDays=len(dcount), months=months, mcount=[mcount[mo] for mo in months],
           swMonth=[sw_month[mo] for mo in months], totSw=sum(m['sw'] for m in R), laughs=sum(bool(LAUGH.search(m['t'])) for m in R),
           replies=sum(bool(m['r']) for m in R), edited=sum(bool(m['e']) for m in R), deleted=sum(m['md'] == 'deleted' for m in R), fwd=sum(bool(m['f']) for m in R), words=sum(len(m['t'].split()) for m in R),
           media=dict(media.most_common()), react=react_tot.most_common(12), hours=hours, wd=wd, busiest=busiest,
           stickers=collections.Counter(m['se'] for m in R if m['se']).most_common(8), sww=collections.Counter(w.lower() for m in R for w in SW.findall(m['t'])).most_common(10)),
    sem=semesters, fire=dict(n=fc, at=loc(fm * 60).strftime('%Y-%m-%d %H:%M'), who=fire_top),
    gap=dict(sec=gap[0], a=[day(gap[1]['d']), nm(gap[1]['u']), short(gap[1]['t'] or gap[1]['md'], 80)], b=[day(gap[2]['d']), nm(gap[2]['u']), short(gap[2]['t'] or gap[2]['md'], 80)]),
    edit=dict(sec=eg, who=nm(em['u']), t=short(em['t'], 100), d=day(em['d'])) if em else None, dejavu=dejavu,
    impRange=[y1[0], y1[-1], y2[0], y2[-1]], meta=CFG,
    courses=count_map(COURSES), panic=count_map(PANIC), campus=count_map(CAMPUS), gags=count_map(GAGS), games=count_map(GAMES),
    lang=lang.most_common(), smash=smash, laugh=[lh, nm(lm['u']), short(lm['t'], 80)], forecast=dict(sw=forecast_sw, slope=round(slope, 2)),
    words=[[w, c] for w, c in all_words.most_common(40)], topicMonth=topic_month, bffs=bffs,
    monthly=monthly, regulars=regulars, regularsOf=len(busy_months), improved=improved, retired=retired, wall=wall, debates=debates, ratio=ratio,
    quiz=quiz, chron=chron, titles=titles, deep=deep, polls=polls, fwd=fwd.most_common(10), domains=domains.most_common(10), pins=pins,
    beloved=beloved, tragic=tragic, game=game, p=people)

json.dump(data, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', total, 'msgs', len(people), 'people', round(len(json.dumps(data, ensure_ascii=False)) / 1024), 'KB')
