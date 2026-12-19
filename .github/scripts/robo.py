# Автоактивация оплат Robokassa. Ничего личного в лог не пишет (репозиторий публичный).
import os, json, time, hashlib, base64, urllib.request, urllib.error, re

LOGIN = 'Jamli'
P2 = os.environ.get('ROBO_PASS2', '')
KD = os.environ.get('KD_TOKEN', '')
QURL = 'https://ntfy.sh/ugq-af43161359a999ea'
DATA_API = 'https://api.github.com/repos/chamsutdinov-bot/klyuchi-data/contents/buyers.json'
DAY = 24*60*60*1000
HALF = 183*DAY
TERMS = {'m': 30*DAY, 'h': HALF, 'y': 365*DAY, 'f': 100*365*DAY}
PRICE = {'m': 390, 'h': 1990, 'y': 2990, 'f': 1990}
ALPH = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
STATE = '.github/robo-state.json'
UGC_API = 'https://d5davp2fci85npggpfdv.laqt4bj7.apigw.yandexcloud.net'   # 19.12.2026: сервер UG Карты — подарок Universal Gym за карту
NOW = int(time.time()*1000)
# 07.12.2026 15:20: «Приведи друга». Тому, кто привёл, — дни к его подписке: 15 / 45 / 90 за друга с месяцем / полгодом / годом; другу бонусные дни
RURL = 'https://ntfy.sh/ugr-3232c5bbe1d887ed'   # заявки на участие из приложения {c, ph, pp, nm, a}
REF_API = 'https://api.github.com/repos/chamsutdinov-bot/klyuchi-data/contents/ref.json'
BLOG_API = 'https://api.github.com/repos/chamsutdinov-bot/klyuchi-data/contents/blog.json'   # 07.12.2026: блогеры — владелец добавляет в «Ключах»
BURL = 'https://ntfy.sh/ugb-72e881cec34d88c1'   # регистрация блогера из приложения {c, k, ph, nm, ig}
PAYB = 50   # блогеру 50 ₽ за каждый оплаченный месяц клиента: 50 / 300 / 600 разом
BONUS = {'m': 7*DAY, 'h': 30*DAY, 'y': 60*DAY}
MON = {'m': 1, 'h': 6, 'y': 12}
REWARD = {'m': 15*DAY, 'h': 45*DAY, 'y': 90*DAY}   # тому, кто привёл

def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')

def rj(path, default):
    try:
        with open(path, encoding='utf-8') as f: return json.load(f)
    except Exception: return default

def wj(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, separators=(',', ':'))

def check_char(body):
    return ALPH[sum(ALPH.index(c)*(i+1) for i, c in enumerate(body)) % 32]

def parse_key(k):
    m = re.fullmatch(r'([A-Z]{2})-([0-9A-Z]{4})-([0-9A-Z]{4})-([0-9A-Z]{4})', (k or '').upper())
    if not m: return None
    app, body = m.group(1), m.group(2)+m.group(3)+m.group(4)
    if app not in ('UG', 'UW', 'UP') or any(c not in ALPH for c in body) or check_char(body[:11]) != body[11]: return None
    return {'app': app, 'body': body, 'key': f'{app}-{m.group(2)}-{m.group(3)}-{m.group(4)}'}

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def shard(k):
    h = sha(f"UGK|{k['app']}|{k['body']}")
    path = f"list/{k['app']}/{h[:2]}.json"
    d = rj(path, {})
    d.setdefault('a', {}); d.setdefault('b', []); d.setdefault('m', [])
    if isinstance(d['a'], list): d['a'] = {x: NOW+HALF for x in d['a']}
    return path, h[2:18], d

def set_phone(app, num, u):
    h = sha(f'UGP|{app}|{num}')
    path = f'list/{app}/p/{h[:2]}.json'
    d = rj(path, {}); d[h[2:18]] = u; wj(path, d)

def bump(app):
    st = rj('list/stats.json', {}); st.setdefault(app, {'a': 0, 'b': 0}); st[app]['a'] += 1; wj('list/stats.json', st)

def gh_buyers():
    t = json.loads(get(DATA_API+'?t=%d' % NOW, {'Authorization': 'Bearer '+KD, 'Accept': 'application/vnd.github+json'}))
    return json.loads(base64.b64decode(t['content']).decode('utf-8')), t['sha']

def gh_put_buyers(d, s):
    body = json.dumps({'message': 'Автоактивация', 'content': base64.b64encode(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode()).decode(), 'sha': s}).encode()
    req = urllib.request.Request(DATA_API, data=body, method='PUT', headers={'Authorization': 'Bearer '+KD, 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())['content']['sha']

def gh_get(url, default):
    try: t = json.loads(get(url+'?t=%d' % NOW, {'Authorization': 'Bearer '+KD, 'Accept': 'application/vnd.github+json'}))
    except urllib.error.HTTPError as e:
        if e.code == 404: return default, None
        raise
    return json.loads(base64.b64decode(t['content']).decode('utf-8')), t['sha']

def gh_put(url, d, s, msg):
    b = {'message': msg, 'content': base64.b64encode(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode()).decode()}
    if s: b['sha'] = s
    req = urllib.request.Request(url, data=json.dumps(b).encode(), method='PUT', headers={'Authorization': 'Bearer '+KD, 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())['content']['sha']

def ref_code(num): return 'U' + sha('UGR|' + num)[:7].upper()

def ref_new():
    return {'u': {}, 'f': {}, 'p': {}, 'h': {}}

def year_ok(B, num):
    # 07.12.2026 15:20: участвовать может любой, у кого активна подписка (хотя бы месяц) на этот номер — Men или Woman
    return any((B.get(k) or {}).get('u', 0) > NOW for k in (num, 'UW:'+num))

def ref_sum(R, code):
    cnt = days = 0
    for f in R['f'].values():
        if f.get('c') != code: continue
        cnt += 1; days += f.get('d', 0)
    return {'f': cnt, 'd': days}

def op_state(inv):
    sig = hashlib.md5(f'{LOGIN}:{inv}:{P2}'.encode()).hexdigest()
    x = get(f'https://auth.robokassa.ru/Merchant/WebService/Service.asmx/OpStateExt?MerchantLogin={LOGIN}&InvoiceID={inv}&Signature={sig}')
    rc = re.search(r'<Result>\s*<Code>(\d+)</Code>', x)
    st = re.search(r'<State>\s*<Code>(\d+)</Code>', x)
    out = re.search(r'<OutSum>([\d.,]+)</OutSum>', x)
    return (int(rc.group(1)) if rc else -1, int(st.group(1)) if st else -1, float(out.group(1).replace(',', '.')) if out else 0.0)

def extend(B, num, add):
    # добавить дни к активной подписке того, кто привёл (Men или Woman)
    for key, app in ((num, 'UG'), ('UW:'+num, 'UW')):
        r = B.get(key)
        if not (r and r.get('u', 0) > NOW): continue
        r['u'] += add; k = parse_key(r.get('k'))
        if k:
            path, sid, S = shard(k)
            if sid in S['a']: S['a'][sid] = r['u']; wj(path, S)
        set_phone(app, num, r['u'])
        return True
    return False

def activate(B, m, k, R=None, ops=None, BL=None, bops=None):
    num = re.sub(r'\D', '', str(m['ph']))
    app = k['app']; pl = 'f' if app == 'UP' else ('g' if m.get('pl') == 'g' else (m.get('pl') if m.get('pl') in ('m', 'h', 'y') else 'h'))
    T = int(m.get('mo', 1)) * 30 * DAY if pl == 'g' else TERMS[pl]; key = num if app == 'UG' else f'{app}:{num}'
    path, sid, S = shard(k)
    if sid in S['b']: return 'blocked'
    for n, r in B.items():
        if r.get('k') == k['key'] and n != key: return 'other-owner'
    rec = B.get(key); ext = None
    rc = str(m.get('rf') or '').upper()
    if R is not None and app in ('UG', 'UW') and pl in MON:
        if not rec and rc in R['u'] and year_ok(B, R['u'][rc].get('ph', '')) and R['u'][rc].get('ph') != num and not any(x.get('ph') == num for x in R['u'].values()):
            T += BONUS[pl]   # новый клиент по ссылке друга: бонусные дни
            ext = (R['u'][rc]['ph'], REWARD[pl])   # тому, кто привёл: дни к его подписке (после записи покупки)
            ops.append(('fn', key, {'c': rc, 'pl': pl, 't': NOW, 'd': REWARD[pl]//DAY}))
    if BL is not None and app in ('UG', 'UW') and pl in MON:
        if not rec and rc in BL['u'] and BL['u'][rc].get('ph') != num:
            T += BONUS[pl]   # клиент по ссылке блогера: те же бонусные дни
            bops.append(('fn', key, {'c': rc, 'pl': pl, 't': NOW, 'n': MON[pl]}))
        elif rec and key in BL['f'] and not BL['f'][key].get('rt'):
            bops.append(('fa', key, MON[pl]))   # клиент блогера продлил — ещё начисление
    if not rec:
        u = NOW+T; B[key] = {'k': k['key'], 'u': u, 't': NOW, 'pl': pl}; bump(app)
    elif rec.get('k') == k['key']:
        u = max(NOW, rec.get('u', 0))+T; rec['u'] = u; rec['pl'] = pl
    else:
        u = max(NOW, rec.get('u', 0))+T
        old = parse_key(rec.get('k'))
        if old:
            op, oid, O = shard(old)
            if op == path: O = S
            O['a'].pop(oid, None)
            if oid not in O['m']: O['m'].append(oid)
            if op != path: wj(op, O)
        rec.setdefault('old', []).append(rec.get('k')); rec['k'] = k['key']; rec['u'] = u; rec['pl'] = pl
    S['a'][sid] = u; S['m'] = [x for x in S['m'] if x != sid]; wj(path, S)
    set_phone(app, num, u)
    if ext: extend(B, ext[0], ext[1])
    return 'ok'

VURL = 'https://ntfy.sh/ugv-33bf84a6f528b327'

def visits(state):
    # посещения Universal Gym: приложение шлёт в ntfy {v:случайный id устройства}; считаем по дням (Москва)
    import datetime
    last = state.get('vt', 0)
    try: tx = get(VURL+'/json?poll=1&since=12h')
    except Exception: print('посещения: нет ответа'); return
    V = rj('list/visits.json', {'all': 0, 'days': {}, 'ids': {}})
    V.setdefault('ids', {}); n = 0
    for line in tx.splitlines():
        try:
            e = json.loads(line); tm = int(e.get('time', 0))
            if tm <= last: continue
            m = json.loads(e.get('message') or '{}'); vid = str(m.get('v', ''))[:24]
            inst = 1 if m.get('i') else 0
            gg = m.get('g') if m.get('g') in ('m', 'w') else ''
        except Exception: continue
        day = (datetime.datetime.utcfromtimestamp(tm)+datetime.timedelta(hours=3)).strftime('%Y-%m-%d')
        d = V['days'].setdefault(day, {'n': 0, 'u': 0}); ids = V['ids'].setdefault(day, [])
        d['n'] += 1; V['all'] += 1; n += 1
        if gg: d[gg] = d.get(gg, 0) + 1; V['all' + gg] = V.get('all' + gg, 0) + 1
        h = hashlib.sha256(vid.encode()).hexdigest()[:10]
        if vid and h not in ids: ids.append(h); d['u'] += 1
        if inst and vid:
            IL = V.setdefault('inst', [])
            if h not in IL: IL.append(h); V['ic'] = len(IL)
            if gg:
                IG = V.setdefault('inst' + gg, [])
                if h not in IG: IG.append(h); V['ic' + gg] = len(IG)
        state['vt'] = max(state.get('vt', 0), tm)
    for k in sorted(V['ids'])[:-2]: del V['ids'][k]
    if n: wj('list/visits.json', V)
    print('посещений новых:', n)

QVURL = 'https://ntfy.sh/qrv-2078d9574d426166'   # 10.12.2026: Коран — открытия {v: id устройства, i: 1 если с иконки}

def quran_visits(state):
    # Коран: сколько разных людей открывали (u) и сколько открыли с иконки на экране — установили (ic)
    last = state.get('qt', 0)
    try: tx = get(QVURL+'/json?poll=1&since=12h')
    except Exception: print('коран: нет ответа'); return
    Q = rj('list/quran.json', {'all': 0, 'u': 0, 'ic': 0, 'ids': [], 'inst': []})
    n = 0
    for line in tx.splitlines():
        try:
            e = json.loads(line); tm = int(e.get('time', 0))
            if tm <= last: continue
            m = json.loads(e.get('message') or '{}'); vid = str(m.get('v', ''))[:24]
            inst = 1 if m.get('i') else 0
        except Exception: continue
        state['qt'] = max(state.get('qt', 0), tm)
        if not vid: continue
        Q['all'] += 1; n += 1
        h = hashlib.sha256(vid.encode()).hexdigest()[:10]
        if h not in Q['ids']: Q['ids'].append(h); Q['u'] = len(Q['ids'])
        if inst and h not in Q['inst']: Q['inst'].append(h); Q['ic'] = len(Q['inst'])
    if n: wj('list/quran.json', Q)
    print('коран, открытий новых:', n)

def apply_ops(R, ops):
    for op in ops:
        if op[0] == 'u': R['u'][op[1]] = op[2]
        elif op[0] == 'fn': R['f'][op[1]] = op[2]
        elif op[0] == 'fa' and op[1] in R['f']: R['f'][op[1]]['n'] += op[2]
        elif op[0] == 'um' and op[1] in R['u']: R['u'][op[1]].update(op[2])

def refs_reg(B, R, state, ops):
    # заявки на участие: код = от номера покупки, проверяем годовую подписку
    last = state.get('rt', 0)
    try: tx = get(RURL+'/json?poll=1&since=24h')
    except Exception: print('приведи друга: нет ответа'); return
    n = 0
    for line in tx.splitlines():
        try:
            e = json.loads(line); tm = int(e.get('time', 0))
            if tm <= last: continue
            m = json.loads(e.get('message') or '{}')
        except Exception: continue
        state['rt'] = max(state.get('rt', 0), tm)
        num = re.sub(r'\D', '', str(m.get('ph', '')))[:15]
        if len(num) < 10 or str(m.get('c', '')).upper() != ref_code(num): continue
        old = R['u'].get(m['c'].upper(), {})
        rec = {'ph': num, 'pp': num, 'nm': str(m.get('nm', ''))[:40], 't': old.get('t', NOW)}
        ops.append(('u', m['c'].upper(), rec)); n += 1
    print('приведи друга, заявок:', n)

def blog_sum(BL, code):
    acc = act = cnt = 0
    for f in BL['f'].values():
        if f.get('c') != code: continue
        cnt += 1
        if not f.get('rt'):
            acc += PAYB*f['n']
            if f['t']+f['n']*30*DAY > NOW: act += 1
    paid = BL['p'].get(code, 0)
    return {'f': cnt, 'a': act, 'acc': acc, 'paid': paid, 'due': max(0, acc-paid)}

def blog_reg(BL, state, bops):
    # блогер ввёл в приложении номер + ключ от владельца + имя + инстаграм — сохраняем, если ключ верный
    last = state.get('bt', 0)
    try: tx = get(BURL+'/json?poll=1&since=24h')
    except Exception: print('блогеры: нет ответа'); return
    n = 0
    for line in tx.splitlines():
        try:
            e = json.loads(line); tm = int(e.get('time', 0))
            if tm <= last: continue
            m = json.loads(e.get('message') or '{}')
        except Exception: continue
        state['bt'] = max(state.get('bt', 0), tm)
        num = re.sub(r'\D', '', str(m.get('ph', '')))[:15]; c = 'B' + sha('UGB|' + num)[:7].upper()
        u = BL['u'].get(c)
        if not u or str(m.get('k', '')).upper() != u.get('k'): continue
        bops.append(('um', c, {'nm': str(m.get('nm', ''))[:40] or u.get('nm', ''), 'ig': str(m.get('ig', '')).strip().lstrip('@')[:40], 'rg': NOW})); n += 1
    print('блогеры, регистраций:', n)

def blog_pub(BL):
    # кабинет блогера: файл по секретному пути (код + ключ), полный отчёт без полных номеров клиентов
    for code, u in BL['u'].items():
        if not u.get('k'): continue
        d = blog_sum(BL, code); d['ok'] = 1; d['h'] = BL['h'].get(code, [])[-24:]
        d['nm'] = u.get('nm', ''); d['ig'] = u.get('ig', '')
        d['cl'] = [{'p': '•••' + n[-4:], 'pl': f['pl'], 't': f['t'], 's': 0 if f.get('rt') else PAYB*f['n'], 'r': 1 if f.get('rt') else 0}
                   for n, f in sorted(BL['f'].items(), key=lambda x: -x[1]['t']) if f.get('c') == code][:200]
        path = 'list/blog/%s.json' % sha('UGBP|'+code+'|'+u['k'])[:16]
        if rj(path, None) != d: wj(path, d)

def refs_pub(B, R):
    # публичные файлы личного кабинета: только цифры, без номеров
    for code, u in R['u'].items():
        d = ref_sum(R, code); d['ok'] = 1 if year_ok(B, u.get('ph', '')) else 0
        path = 'list/ref/%s.json' % sha('UGRP|'+code)[:16]
        if rj(path, None) != d: wj(path, d)

def ugc(path, body):
    req = urllib.request.Request(UGC_API + path, data=json.dumps(body).encode(), method='POST', headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read())
        except Exception: return {'ok': False}

def gifts(B, reqs_g, done):
    # подарок от UG Карты: токен подтверждён клиентом в @ugcard_bot, номер совпадает → подписка на 1/2/3 месяца
    for tok, m in reqs_g.items():
        k = parse_key(m.get('k'))
        if not k or k['app'] not in ('UG', 'UW'): done[tok] = NOW; continue
        try: st = ugc('/api/ug/gift/status', {'token': tok, 'ph': m.get('ph')})
        except Exception: print('подарок: сервер UG Карты не ответил'); continue
        if not st.get('ok') or st.get('status') == 'used' or st.get('phone_ok') is False or st.get('app') != k['app']: done[tok] = NOW; print('подарок: не подходит'); continue
        if st.get('status') != 'confirmed': continue   # ждём кнопку «Подтвердить» в боте
        r = activate(B, dict(m, pl='g', mo=int(st.get('months') or 1)), k)
        if r == 'ok': ugc('/api/ug/gift/used', {'token': tok})
        done[tok] = NOW; print('подарок →', r)

def main():
    state = rj(STATE, {'done': {}}); done = state.setdefault('done', {})
    visits(state); quran_visits(state); wj(STATE, state)
    if not P2 or not KD:
        print('нет секретов ROBO_PASS2 / KD_TOKEN'); return
    for i in [i for i, t in done.items() if NOW-t > 60*DAY]: del done[i]
    B, Bs = gh_buyers(); B0 = json.dumps(B, sort_keys=True)
    R, Rs = gh_get(REF_API, ref_new())
    for k in ref_new(): R.setdefault(k, {})
    BL, BLs = gh_get(BLOG_API, ref_new())
    for k in ref_new(): BL.setdefault(k, {})
    ops = []; bops = []
    blog_reg(BL, state, bops); apply_ops(BL, bops)
    refs_reg(B, R, state, ops); apply_ops(R, ops); n0 = len(ops)
    tx = get(QURL+'/json?poll=1&since=24h')
    reqs = {}; reqs_g = {}
    for line in tx.splitlines():
        try:
            m = json.loads(json.loads(line).get('message') or '{}')
        except Exception: continue
        inv = str(m.get('inv') or '')
        g = str(m.get('gift') or '')
        if re.fullmatch(r'[a-f0-9]{32}', g) and m.get('k') and m.get('ph') and g not in done: reqs_g[g] = m; continue
        if inv.isdigit() and m.get('k') and m.get('ph') and inv not in done: reqs[inv] = m
    gifts(B, reqs_g, done)
    if not reqs: print('заявок нет')
    for inv, m in sorted(reqs.items()):
        try: rc, st, out = op_state(inv)
        except Exception as e: print('robokassa: нет ответа'); continue
        if rc != 0 or st != 100: continue
        k = parse_key(m['k'])
        pl = 'f' if k and k['app'] == 'UP' else m.get('pl', 'h')
        if not k or out + 0.01 < PRICE.get(pl, 1990):
            done[inv] = NOW; print('платёж', inv, 'не подходит'); continue
        nb = len(ops); bb = len(bops); r = activate(B, m, k, R, ops, BL, bops); apply_ops(R, ops[nb:]); apply_ops(BL, bops[bb:]); done[inv] = NOW
        print('платёж', inv, '→', r)
    if json.dumps(B, sort_keys=True) != B0: gh_put_buyers(B, Bs)
    if ops:
        for t in range(3):
            try: gh_put(REF_API, R, Rs, 'Приведи друга'); break
            except urllib.error.HTTPError as e:
                if e.code not in (409, 422) or t == 2: raise
                R, Rs = gh_get(REF_API, ref_new())   # владелец в «Ключах» поменял данные — берём свежие и повторяем
                for k in ref_new(): R.setdefault(k, {})
                apply_ops(R, ops)
    if bops:
        for t in range(3):
            try: gh_put(BLOG_API, BL, BLs, 'Блогеры'); break
            except urllib.error.HTTPError as e:
                if e.code not in (409, 422) or t == 2: raise
                BL, BLs = gh_get(BLOG_API, ref_new())
                for k in ref_new(): BL.setdefault(k, {})
                apply_ops(BL, bops)
    refs_pub(B, R)
    blog_pub(BL)
    wj(STATE, state)

main()
