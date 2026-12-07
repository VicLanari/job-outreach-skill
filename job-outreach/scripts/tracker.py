#!/usr/bin/env python3
"""
tracker.py: the outreach ledger for the job-outreach skill (Python 3 stdlib only).

One SQLite file per workspace (<workspace>/tracker.db) holds companies, emails and settings.
The send rules live HERE, not in the prompt, so a scheduled run cannot talk itself past them:
daily cap, send days, pause switch, one first email per company, at most one follow-up,
do-not-contact, and the bounce guard.

Usage: python3 tracker.py --ws <workspace> <command> [options]
Commands print JSON (or a table / markdown where noted).
"""
import argparse, json, os, re, sqlite3, sys
from datetime import date, datetime, timedelta, timezone

SCHEMA = """
create table if not exists companies (
  id integer primary key, name text not null, domain text, website text, email text,
  email_source text, contact_name text, contact_role text, location text, category text,
  source text, priority integer default 2, status text default 'discovered',
  summary text, fit_reason text, brief_path text, notes text,
  created_at text default (datetime('now')), updated_at text default (datetime('now'))
);
create unique index if not exists companies_domain on companies(domain) where domain is not null and domain != '';
create table if not exists emails (
  id integer primary key, company_id integer not null references companies(id),
  kind text default 'first', parent_email_id integer, to_email text not null,
  subject text not null, body text not null, attachment text, variant text,
  status text default 'draft', approved_by text, scheduled_for text,
  sent_at text, message_id text, thread_id text, follow_up_due text,
  reply_at text, reply_sentiment text, reply_snippet text, outcome text, bounce_detail text,
  created_at text default (datetime('now'))
);
create table if not exists settings (key text primary key, value text);
"""

DEFAULTS = {
    'daily_cap': '10',          # emails per send day, follow-ups included
    'send_days': '1,2,3,4,5',   # ISO weekdays (1 = Monday)
    'followup_days': '10',      # days before the one follow-up
    'no_reply_days': '14',      # days after the follow-up before giving up
    'approval_mode': 'review',  # review = the person approves every email; auto = scheduled run may approve template emails
    'paused': '0',
    'max_bounce_rate': '0.10',  # over this (7 days, 20+ sends) nothing is sent
}

COMPANY_STATUSES = ['discovered', 'researched', 'drafted', 'contacted', 'replied', 'no_reply',
                    'excluded', 'do_not_contact']
EMAIL_STATUSES = ['draft', 'approved', 'sent', 'bounced', 'cancelled']


def connect(ws):
    os.makedirs(ws, exist_ok=True)
    db = sqlite3.connect(os.path.join(ws, 'tracker.db'))
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    for k, v in DEFAULTS.items():
        db.execute('insert or ignore into settings(key, value) values (?, ?)', (k, v))
    db.commit()
    return db


def setting(db, key):
    return db.execute('select value from settings where key=?', (key,)).fetchone()['value']


def out(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


def domain_of(url_or_email):
    s = (url_or_email or '').strip().lower()
    if not s:
        return None
    if '@' in s and '/' not in s:
        s = s.split('@', 1)[1]
    s = re.sub(r'^[a-z]+://', '', s).split('/')[0].split(':')[0]
    return s[4:] if s.startswith('www.') else s or None


def today():
    return date.today()


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def die(msg):
    print(json.dumps({'error': msg}), file=sys.stderr)
    sys.exit(1)


# ---------------- companies ----------------

def cmd_add(db, a):
    """Upsert companies from a JSON array on stdin. Matches on domain, then exact name."""
    items = json.load(sys.stdin)
    added, updated = [], []
    fields = ['name', 'website', 'email', 'email_source', 'contact_name', 'contact_role', 'location',
              'category', 'source', 'priority', 'summary', 'fit_reason', 'notes']
    for it in items:
        if not it.get('name'):
            continue
        dom = domain_of(it.get('website')) or None
        hit = None
        if dom:
            hit = db.execute('select * from companies where domain=?', (dom,)).fetchone()
        if not hit:
            hit = db.execute('select * from companies where lower(name)=lower(?)', (it['name'],)).fetchone()
        if hit:
            sets = {k: it[k] for k in fields if k in it and it[k] not in (None, '')}
            if dom and not hit['domain']:
                sets['domain'] = dom
            if sets:
                db.execute('update companies set ' + ', '.join(f'{k}=?' for k in sets) +
                           ", updated_at=datetime('now') where id=?", (*sets.values(), hit['id']))
            updated.append(hit['id'])
        else:
            vals = {k: it.get(k) for k in fields if it.get(k) not in (None, '')}
            vals['domain'] = dom
            cur = db.execute(f'insert into companies ({",".join(vals)}) values ({",".join("?" * len(vals))})',
                             tuple(vals.values()))
            added.append(cur.lastrowid)
    db.commit()
    out({'added': added, 'updated': updated})


def cmd_list(db, a):
    q = 'select id, name, location, category, status, priority, email, contact_name, summary from companies'
    args = []
    if a.status:
        q += ' where status=?'
        args.append(a.status)
    q += ' order by priority, id'
    out(rows(db.execute(q, args)))


def cmd_show(db, a):
    c = db.execute('select * from companies where id=?', (a.id,)).fetchone()
    if not c:
        die(f'no company {a.id}')
    out({'company': dict(c), 'emails': rows(db.execute('select * from emails where company_id=? order by id', (a.id,)))})


def cmd_status(db, a):
    if a.status not in COMPANY_STATUSES:
        die(f'status must be one of {COMPANY_STATUSES}')
    c = db.execute('select status, notes from companies where id=?', (a.id,)).fetchone()
    if not c:
        die(f'no company {a.id}')
    if c['status'] == 'do_not_contact' and a.status != 'do_not_contact':
        die('do_not_contact is permanent')
    note = c['notes'] or ''
    if a.note:
        note = (note + '\n' if note else '') + f'{today()}: {a.note}'
    db.execute("update companies set status=?, notes=?, updated_at=datetime('now') where id=?", (a.status, note, a.id))
    if a.status in ('excluded', 'do_not_contact'):
        db.execute("update emails set status='cancelled' where company_id=? and status in ('draft','approved')", (a.id,))
    db.commit()
    out({'id': a.id, 'status': a.status})


def cmd_research(db, a):
    """Store the research result: a 1-2 sentence summary, why it fits, the brief file."""
    sets = {'summary': a.summary, 'status': 'researched'}
    if a.fit:
        sets['fit_reason'] = a.fit
    if a.brief:
        sets['brief_path'] = os.path.abspath(a.brief)
    db.execute('update companies set ' + ', '.join(f'{k}=?' for k in sets) +
               ", updated_at=datetime('now') where id=?", (*sets.values(), a.id))
    db.commit()
    out({'id': a.id, 'status': 'researched'})


# ---------------- emails ----------------

def ever_reached(db, company_id):
    return db.execute("select 1 from emails where company_id=? and kind='first' and status='sent'",
                      (company_id,)).fetchone() is not None


def cmd_draft(db, a):
    c = db.execute('select * from companies where id=?', (a.id,)).fetchone()
    if not c:
        die(f'no company {a.id}')
    if c['status'] in ('excluded', 'do_not_contact'):
        die(f'company is {c["status"]}')
    body = open(a.body_file, encoding='utf-8').read().strip()
    if '—' in body or '{' in body or '}' in body:
        die('body contains an em dash or template braces; fix it')
    kind = 'followup' if a.parent else 'first'
    if kind == 'first':
        if ever_reached(db, a.id):
            die('this company already got a first email; only one follow-up is allowed')
        db.execute("update emails set status='cancelled' where company_id=? and kind='first' and status in ('draft','approved')", (a.id,))
    else:
        p = db.execute('select * from emails where id=?', (a.parent,)).fetchone()
        if not p or p['status'] != 'sent' or p['kind'] != 'first':
            die('a follow-up needs a sent first email as --parent')
        if db.execute("select 1 from emails where parent_email_id=? and status!='cancelled'", (a.parent,)).fetchone():
            die('that email already has a follow-up')
        if p['reply_at']:
            die('the company already replied; answer it yourself instead of following up')
    to = a.to or c['email']
    if not to:
        die('no recipient: pass --to or store the company email first')
    status = 'approved' if a.approve else 'draft'
    cur = db.execute('insert into emails (company_id, kind, parent_email_id, to_email, subject, body, attachment, variant, status, approved_by) '
                     'values (?,?,?,?,?,?,?,?,?,?)',
                     (a.id, kind, a.parent, to, a.subject, body, a.attach, a.variant, status, 'auto' if a.approve else None))
    if kind == 'first':
        db.execute("update companies set status='drafted', updated_at=datetime('now') where id=?", (a.id,))
    db.commit()
    out({'email_id': cur.lastrowid, 'status': status})


def cmd_approve(db, a):
    if a.all_drafts:
        cur = db.execute("update emails set status='approved', approved_by='person' where status='draft'")
    else:
        cur = db.execute("update emails set status='approved', approved_by='person' where id=? and status='draft'", (a.email,))
    db.commit()
    out({'approved': cur.rowcount})


def cmd_emails(db, a):
    q = ('select e.id, e.company_id, c.name company, e.kind, e.to_email, e.subject, e.status, e.variant, '
         'e.sent_at, e.reply_sentiment from emails e join companies c on c.id=e.company_id')
    args = []
    if a.status:
        q += ' where e.status=?'
        args.append(a.status)
    out(rows(db.execute(q + ' order by e.id', args)))


def bounce_rate(db):
    since = (today() - timedelta(days=7)).isoformat()
    r = db.execute("select count(*) n, sum(status='bounced') b from emails where sent_at >= ? and status in ('sent','bounced')",
                   (since,)).fetchone()
    n, b = r['n'] or 0, r['b'] or 0
    return n, b, (b / n if n else 0.0)


def sent_on(db, d):
    return db.execute("select count(*) n from emails where substr(sent_at,1,10)=? and status in ('sent','bounced')",
                      (d.isoformat(),)).fetchone()['n']


def cmd_plan(db, a):
    """What may go out today. The scheduled run sends exactly this list and nothing else."""
    d = date.fromisoformat(a.date) if a.date else today()
    reasons = []
    if setting(db, 'paused') == '1':
        reasons.append('paused')
    if str(d.isoweekday()) not in setting(db, 'send_days').split(','):
        reasons.append(f'{d} is not a send day')
    n, b, rate = bounce_rate(db)
    if n >= 20 and rate > float(setting(db, 'max_bounce_rate')):
        reasons.append(f'bounce guard: {b}/{n} bounced in 7 days')
    room = max(0, int(setting(db, 'daily_cap')) - sent_on(db, d))
    if reasons:
        out({'date': d, 'send': [], 'room': 0, 'blocked': reasons})
        return
    q = ("select e.*, c.name company, p.thread_id parent_thread_id from emails e join companies c on c.id=e.company_id "
         "left join emails p on p.id=e.parent_email_id "
         "where e.status='approved' and c.status not in ('excluded','do_not_contact') "
         "and (e.scheduled_for is null or e.scheduled_for <= ?) "
         "order by (e.kind='followup') desc, c.priority, e.id")
    cand = rows(db.execute(q, (d.isoformat(),)))
    send = []
    for e in cand:
        if len(send) >= room:
            break
        if e['kind'] == 'first' and ever_reached(db, e['company_id']):
            continue
        if e['kind'] == 'followup' and not e['parent_thread_id']:
            continue
        send.append({k: e[k] for k in ('id', 'company', 'kind', 'to_email', 'subject', 'body', 'attachment', 'parent_thread_id')})
    waiting = len(cand) - len(send)
    out({'date': d, 'room': room, 'send': send, 'approved_waiting_after_today': waiting,
         'drafts_needing_approval': db.execute("select count(*) n from emails where status='draft'").fetchone()['n']})


def cmd_schedule(db, a):
    db.execute("update emails set scheduled_for=? where id=?", (a.date, a.email))
    db.commit()
    out({'email': a.email, 'scheduled_for': a.date})


def cmd_mark_sent(db, a):
    e = db.execute('select * from emails where id=?', (a.email,)).fetchone()
    if not e or e['status'] != 'approved':
        die('only an approved email can be marked sent')
    due = (today() + timedelta(days=int(setting(db, 'followup_days')))).isoformat() if e['kind'] == 'first' else None
    db.execute("update emails set status='sent', sent_at=?, message_id=?, thread_id=?, follow_up_due=? where id=?",
               (now_iso(), a.message_id, a.thread_id, due, a.email))
    db.execute("update companies set status='contacted', updated_at=datetime('now') where id=? and status not in ('replied','do_not_contact')",
               (e['company_id'],))
    db.commit()
    out({'email': a.email, 'status': 'sent', 'follow_up_due': due})


def first_of(db, email_id):
    e = db.execute('select * from emails where id=?', (email_id,)).fetchone()
    if e and e['kind'] == 'followup':
        e = db.execute('select * from emails where id=?', (e['parent_email_id'],)).fetchone()
    return e


def cmd_mark_reply(db, a):
    first = first_of(db, a.email)
    if not first:
        die(f'no email {a.email}')
    target = first
    fu = db.execute("select * from emails where parent_email_id=? and status='sent'", (first['id'],)).fetchone()
    if fu and a.at and fu['sent_at'] and a.at >= fu['sent_at'][:10]:
        target = fu
    db.execute('update emails set reply_at=?, reply_sentiment=?, reply_snippet=? where id=?',
               (a.at or today().isoformat(), a.sentiment, (a.snippet or '')[:200], target['id']))
    db.execute("update emails set status='cancelled' where parent_email_id=? and status in ('draft','approved')", (first['id'],))
    db.execute("update companies set status='replied', updated_at=datetime('now') where id=? and status!='do_not_contact'",
               (first['company_id'],))
    db.commit()
    out({'recorded_on_email': target['id'], 'sentiment': a.sentiment})


def cmd_mark_outcome(db, a):
    db.execute('update emails set outcome=? where id=?', (a.outcome, first_of(db, a.email)['id']))
    db.commit()
    out({'email': a.email, 'outcome': a.outcome})


def cmd_mark_bounced(db, a):
    e = db.execute('select * from emails where id=?', (a.email,)).fetchone()
    if not e:
        die(f'no email {a.email}')
    db.execute("update emails set status='bounced', bounce_detail=? where id=?", (a.detail, a.email))
    db.execute("update companies set status='discovered', email=null, notes=coalesce(notes||char(10),'')||? where id=?",
               (f'{today()}: {e["to_email"]} bounced ({a.detail or "no detail"})', e['company_id']))
    db.commit()
    out({'email': a.email, 'status': 'bounced'})


def cmd_due_followups(db, a):
    """First emails past their follow-up date, unanswered, with no follow-up yet."""
    q = ("select e.id email_id, e.company_id, c.name company, e.to_email, e.subject, e.sent_at, e.thread_id "
         "from emails e join companies c on c.id=e.company_id "
         "where e.kind='first' and e.status='sent' and e.reply_at is null and e.follow_up_due <= ? "
         "and c.status not in ('excluded','do_not_contact','replied') "
         "and not exists (select 1 from emails f where f.parent_email_id=e.id and f.status!='cancelled')")
    out(rows(db.execute(q, (today().isoformat(),))))


def cmd_expire(db, a):
    """Mark companies no_reply when the follow-up got nothing for no_reply_days."""
    cutoff = (today() - timedelta(days=int(setting(db, 'no_reply_days')))).isoformat()
    cur = db.execute("update companies set status='no_reply', updated_at=datetime('now') where status='contacted' and id in ("
                     "select f.company_id from emails f join emails p on p.id=f.parent_email_id "
                     "where f.kind='followup' and f.status='sent' and f.sent_at < ? and p.reply_at is null and f.reply_at is null)",
                     (cutoff,))
    db.commit()
    out({'marked_no_reply': cur.rowcount})


# ---------------- settings, stats, summary ----------------

def cmd_settings(db, a):
    if a.set:
        for kv in a.set:
            k, _, v = kv.partition('=')
            if k not in DEFAULTS:
                die(f'unknown setting {k}; known: {list(DEFAULTS)}')
            if k == 'approval_mode' and v not in ('review', 'auto'):
                die('approval_mode is review or auto')
            db.execute('update settings set value=? where key=?', (v, k))
        db.commit()
    out({r['key']: r['value'] for r in db.execute('select * from settings')})


def cmd_stats(db, a):
    by_status = {r['status']: r['n'] for r in db.execute('select status, count(*) n from companies group by status')}
    em = {r['status']: r['n'] for r in db.execute('select status, count(*) n from emails group by status')}
    firsts = db.execute("select count(*) n from emails where kind='first' and status='sent'").fetchone()['n']
    replies = rows(db.execute("select reply_sentiment s, count(*) n from emails where reply_at is not null group by s"))
    variants = rows(db.execute(
        "select coalesce(e.variant,'-') variant, count(*) sent, "
        "sum(e.reply_at is not null or exists(select 1 from emails f where f.parent_email_id=e.id and f.reply_at is not null)) replied "
        "from emails e where e.kind='first' and e.status in ('sent','bounced') group by e.variant"))
    n, b, rate = bounce_rate(db)
    out({'companies': by_status, 'emails': em, 'first_emails_sent': firsts, 'replies': replies,
         'by_variant': variants, 'bounces_7d': f'{b}/{n}', 'positive_replies': rows(db.execute(
             "select c.name, e.reply_snippet, e.reply_at from emails e join companies c on c.id=e.company_id "
             "where e.reply_sentiment='positive' order by e.reply_at desc"))})


def cmd_summary(db, a):
    """Markdown research summary of researched / drafted companies, written to a file."""
    cs = rows(db.execute("select * from companies where status in ('researched','drafted','contacted','replied') order by priority, id"))
    lines = [f'# Research summary ({today()})', '',
             f'{len(cs)} companies researched. Priority 1 = strongest fit.', '',
             '| # | Company | Location | Why it fits | What they do | Contact |', '|---|---|---|---|---|---|']
    for c in cs:
        contact = (f"{c['contact_name']} ({c['contact_role']}), " if c['contact_name'] else '') + (c['email'] or 'none found')
        cell = lambda s: (s or '').replace('|', '/').replace('\n', ' ')
        lines.append(f"| {c['id']} | {cell(c['name'])} | {cell(c['location'])} | {cell(c['fit_reason'])} | {cell(c['summary'])} | {cell(contact)} |")
    ex = rows(db.execute("select name, notes from companies where status='excluded'"))
    if ex:
        lines += ['', '## Left out', ''] + [f"- {e['name']}: {(e['notes'] or '').splitlines()[-1] if e['notes'] else ''}" for e in ex]
    path = a.out or os.path.join(a.ws, 'reports', f'research-summary-{today()}.md')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    out({'written': path, 'companies': len(cs)})


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ws', required=True, help='workspace folder')
    s = p.add_subparsers(dest='cmd', required=True)
    s.add_parser('init')
    s.add_parser('add')
    x = s.add_parser('list'); x.add_argument('--status')
    x = s.add_parser('show'); x.add_argument('--id', type=int, required=True)
    x = s.add_parser('status'); x.add_argument('--id', type=int, required=True); x.add_argument('status'); x.add_argument('--note')
    x = s.add_parser('research'); x.add_argument('--id', type=int, required=True); x.add_argument('--summary', required=True)
    x.add_argument('--fit'); x.add_argument('--brief')
    x = s.add_parser('draft'); x.add_argument('--id', type=int, required=True); x.add_argument('--subject', required=True)
    x.add_argument('--body-file', required=True); x.add_argument('--to'); x.add_argument('--attach'); x.add_argument('--variant')
    x.add_argument('--parent', type=int); x.add_argument('--approve', action='store_true')
    x = s.add_parser('approve'); x.add_argument('--email', type=int); x.add_argument('--all-drafts', action='store_true')
    x = s.add_parser('emails'); x.add_argument('--status')
    x = s.add_parser('plan'); x.add_argument('--date')
    x = s.add_parser('schedule'); x.add_argument('--email', type=int, required=True); x.add_argument('--date', required=True)
    x = s.add_parser('mark-sent'); x.add_argument('--email', type=int, required=True)
    x.add_argument('--message-id'); x.add_argument('--thread-id')
    x = s.add_parser('mark-reply'); x.add_argument('--email', type=int, required=True)
    x.add_argument('--sentiment', choices=['positive', 'neutral', 'negative'], required=True); x.add_argument('--snippet'); x.add_argument('--at')
    x = s.add_parser('mark-outcome'); x.add_argument('--email', type=int, required=True)
    x.add_argument('outcome', choices=['call', 'interview', 'offer'])
    x = s.add_parser('mark-bounced'); x.add_argument('--email', type=int, required=True); x.add_argument('--detail')
    s.add_parser('due-followups')
    s.add_parser('expire')
    x = s.add_parser('settings'); x.add_argument('--set', nargs='*')
    s.add_parser('stats')
    x = s.add_parser('summary'); x.add_argument('--out')
    a = p.parse_args()
    a.ws = os.path.abspath(os.path.expanduser(a.ws))
    db = connect(a.ws)
    if a.cmd == 'init':
        out({'workspace': a.ws, 'settings': {r['key']: r['value'] for r in db.execute('select * from settings')}})
        return
    globals()['cmd_' + a.cmd.replace('-', '_')](db, a)


if __name__ == '__main__':
    main()
