"""Snapshot store: read, write and aggregate monthly marketing snapshots.

One JSON file per period lives in the data folder, named by its period id:
    2026-07.json          a calendar month
    2026-Q2.json          a quarter (only written when a quarter is pulled directly)

Everything downstream reads from here, so a quarterly or year-on-year report costs
nothing extra once the months exist.

THE AGGREGATION RULE THAT MATTERS
---------------------------------
Metrics fall into three classes and mixing them up produces wrong numbers:

  SUM        counts of things that happened - posts, reactions, sessions, views,
             downloads, emails delivered, followers gained. Three months add up.

  WEIGHTED   rates - engagement rate, open rate, click rate. These must be
             re-derived from their numerator and denominator, never averaged.
             Averaging three monthly open rates gives the wrong answer whenever
             the sends were different sizes.

  DISTINCT   counts of unique entities - identified companies, companies that
             downloaded a file, companies per product page. These CANNOT be
             summed. A company that visits in April and again in May is one
             company across the quarter, not two. Summing typically overstates
             a quarter by a third or more.

So `aggregate()` sums and re-derives, and refuses to invent distinct counts: it
returns them as None with a `needs_repull` list naming what has to come from a
fresh Leadfeeder pull over the whole period.

Usage:
    python snapshot.py list <data_dir>
    python snapshot.py show <data_dir> <period_id>
    python snapshot.py aggregate <data_dir> <period_id> [<period_id> ...]
"""
import sys
import json
import os
import glob
import datetime

SCHEMA_VERSION = 1

# ---------------------------------------------------------------- period ids

def month_id(d):
    return d.strftime('%Y-%m')


def quarter_id(d):
    return '%d-Q%d' % (d.year, (d.month - 1) // 3 + 1)


def previous_month(today=None):
    """The last full calendar month. This is the skill's default period."""
    today = today or datetime.date.today()
    first_of_this = today.replace(day=1)
    last_of_prev = first_of_this - datetime.timedelta(days=1)
    return month_id(last_of_prev)


def previous_quarter(today=None):
    today = today or datetime.date.today()
    q = (today.month - 1) // 3
    if q == 0:
        return '%d-Q4' % (today.year - 1)
    return '%d-Q%d' % (today.year, q)


def bounds(period_id):
    """Return (start_date, end_date) as ISO strings for a period id."""
    if 'Q' in period_id:
        year, q = period_id.split('-Q')
        year, q = int(year), int(q)
        m0 = (q - 1) * 3 + 1
        start = datetime.date(year, m0, 1)
        end_m = m0 + 2
        nxt = datetime.date(year + (end_m == 12), 1 if end_m == 12 else end_m + 1, 1)
        return start.isoformat(), (nxt - datetime.timedelta(days=1)).isoformat()
    year, m = (int(x) for x in period_id.split('-'))
    start = datetime.date(year, m, 1)
    nxt = datetime.date(year + (m == 12), 1 if m == 12 else m + 1, 1)
    return start.isoformat(), (nxt - datetime.timedelta(days=1)).isoformat()


def months_in(period_id):
    """The month ids that make up a period. A month returns just itself."""
    if 'Q' not in period_id:
        return [period_id]
    year, q = period_id.split('-Q')
    year, q = int(year), int(q)
    return ['%d-%02d' % (year, (q - 1) * 3 + i) for i in (1, 2, 3)]


def previous_comparable(period_id):
    """The period this one should be compared against."""
    if 'Q' in period_id:
        year, q = (int(x) for x in period_id.split('-Q'))
        return '%d-Q4' % (year - 1) if q == 1 else '%d-Q%d' % (year, q - 1)
    year, m = (int(x) for x in period_id.split('-'))
    return '%d-%02d' % (year - 1, 12) if m == 1 else '%d-%02d' % (year, m - 1)


def same_period_last_year(period_id):
    if 'Q' in period_id:
        year, q = period_id.split('-Q')
        return '%d-Q%s' % (int(year) - 1, q)
    year, m = period_id.split('-')
    return '%d-%s' % (int(year) - 1, m)


# ---------------------------------------------------------------- store i/o

def path_for(data_dir, period_id):
    return os.path.join(data_dir, '%s.json' % period_id)


def write(data_dir, period_id, payload):
    os.makedirs(data_dir, exist_ok=True)
    payload.setdefault('schema_version', SCHEMA_VERSION)
    payload['period'] = period_id
    start, end = bounds(period_id)
    payload['start'], payload['end'] = start, end
    payload['captured_at'] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    p = path_for(data_dir, period_id)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return p


def read(data_dir, period_id):
    p = path_for(data_dir, period_id)
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def available(data_dir):
    ids = []
    for p in glob.glob(os.path.join(data_dir, '*.json')):
        name = os.path.basename(p)[:-5]
        if name.startswith('_'):
            continue
        ids.append(name)
    return sorted(ids)


# ---------------------------------------------------------------- aggregation

SUM_LINKEDIN = ('posts', 'reactions', 'comments', 'shares', 'impressions', 'reach', 'followers_gained')
SUM_WEBSITE = ('sessions', 'totalUsers', 'newUsers', 'engagedSessions', 'keyEvents', 'total_views')
DISTINCT_LEADFEEDER = ('companies', 'new_companies', 'icp_companies',
                       'companies_downloading', 'companies_contact', 'companies_form')


def _sum(dicts, keys):
    out = {}
    for k in keys:
        vals = [d.get(k) for d in dicts if isinstance(d.get(k), (int, float))]
        if vals:
            out[k] = sum(vals)
    return out


def aggregate(snapshots, period_id=None):
    """Combine monthly snapshots into one period view.

    Returns (aggregate_dict, needs_repull_list). Rates are re-derived from their
    components; distinct counts are returned as None and named in needs_repull.
    """
    snaps = [s for s in snapshots if s]
    if not snaps:
        return None, ['no snapshots found']
    out = {'period': period_id, 'built_from': [s['period'] for s in snaps],
           'schema_version': SCHEMA_VERSION}
    needs = []

    # ---- LinkedIn ----
    li = [s.get('linkedin', {}) for s in snaps]
    agg = _sum(li, SUM_LINKEDIN)
    if agg.get('impressions'):
        eng = agg.get('reactions', 0) + agg.get('comments', 0) + agg.get('shares', 0)
        agg['engagements'] = eng
        agg['engagement_rate'] = round(eng / agg['impressions'] * 100, 2)
    if agg.get('posts'):
        agg['reactions_per_post'] = round(agg.get('reactions', 0) / agg['posts'], 1)
        agg['impressions_per_post'] = round(agg['impressions'] / agg['posts']) if agg.get('impressions') else None
    totals = [x.get('followers_total') for x in li if x.get('followers_total')]
    if totals:
        agg['followers_total'] = totals[-1]        # end-of-period level, not a sum
    # post types: sum counts, re-derive averages
    by_type = {}
    for x in li:
        for t in x.get('by_type', []):
            b = by_type.setdefault(t['type'], {'posts': 0, 'reactions': 0, 'impressions': 0, 'engagements': 0})
            b['posts'] += t.get('posts', 0)
            b['reactions'] += t.get('reactions', 0)
            b['impressions'] += t.get('impressions', 0)
            b['engagements'] += t.get('engagements', t.get('reactions', 0))
    # engagement rate is re-derived from summed engagements and impressions, never averaged
    agg['by_type'] = sorted(({'type': k,
                              'posts': v['posts'],
                              'reactions': v['reactions'],
                              'impressions': v['impressions'],
                              'engagements': v['engagements'],
                              'avg_reactions': round(v['reactions'] / v['posts'], 1) if v['posts'] else 0,
                              'avg_impressions': round(v['impressions'] / v['posts']) if v['posts'] else 0,
                              'engagement_rate': round(v['engagements'] / v['impressions'] * 100, 2) if v['impressions'] else None}
                             for k, v in by_type.items()),
                            key=lambda x: -x['avg_impressions'])
    # keep EVERY post: a top-10 cut made product-post counts wrong in quarterly views
    posts = [p for x in li for p in x.get('top_posts', [])]
    agg['top_posts'] = sorted(posts, key=lambda p: -p.get('impressions', 0))
    out['linkedin'] = agg

    # ---- Website ----
    wb = [s.get('website', {}) for s in snaps]
    w = _sum(wb, SUM_WEBSITE)
    if w.get('sessions') and w.get('engagedSessions'):
        w['engagement_rate'] = round(w['engagedSessions'] / w['sessions'] * 100, 1)
    ev = {}
    for x in wb:
        for k, v in (x.get('events') or {}).items():
            ev[k] = ev.get(k, 0) + v
    w['events'] = dict(sorted(ev.items(), key=lambda kv: -kv[1]))
    ch = {}
    for x in wb:
        for c in x.get('channels', []):
            b = ch.setdefault(c['channel'], {'sessions': 0, 'engaged': 0.0, 'key_events': 0})
            b['sessions'] += c.get('sessions', 0)
            b['engaged'] += c.get('sessions', 0) * c.get('engagement_rate', 0) / 100
            b['key_events'] += c.get('key_events', 0)
    tot_s = sum(v['sessions'] for v in ch.values()) or 1
    w['channels'] = sorted(({'channel': k, 'sessions': v['sessions'],
                             'share': round(v['sessions'] / tot_s * 100, 1),
                             'engagement_rate': round(v['engaged'] / v['sessions'] * 100, 1) if v['sessions'] else 0,
                             'key_events': v['key_events']}
                            for k, v in ch.items()), key=lambda x: -x['sessions'])
    for field, keyname in (('sections', 'section'), ('news_pages', 'page'), ('pages', 'page')):
        merged = {}
        for x in wb:
            for row in x.get(field, []) or []:
                b = merged.setdefault(row[keyname], {'views': 0, 'users': 0})
                b['views'] += row.get('views', 0)
                b['users'] += row.get('users', 0)      # users double-counts across months
        if merged:
            w[field] = sorted(({keyname: k, **v} for k, v in merged.items()),
                              key=lambda x: -x['views'])[:40]
            if len(snaps) > 1:
                w.setdefault('_notes', []).append(
                    '%s: "users" is summed across months, so a person visiting in two '
                    'months counts twice. Views are exact.' % field)
    w['daily'] = [d for x in wb for d in (x.get('daily') or [])]
    out['website'] = w

    # ---- Leadfeeder: distinct counts cannot be summed ----
    lf_out = {}
    if len(snaps) == 1:
        lf_out = dict(snaps[0].get('leadfeeder', {}))
    else:
        lf = [s.get('leadfeeder', {}) for s in snaps]
        for k in DISTINCT_LEADFEEDER:
            monthly = [x.get(k) for x in lf if isinstance(x.get(k), (int, float))]
            lf_out[k] = None
            lf_out[k + '_monthly'] = monthly
            if monthly:
                lf_out[k + '_sum_if_double_counted'] = sum(monthly)
        lf_out['visits'] = sum(x.get('visits', 0) for x in lf)     # visits DO sum
        needs.append('leadfeeder distinct company counts — re-pull over the full period')
        lf_out['_note'] = ('Distinct company counts are deliberately blank: they cannot be '
                           'summed across months. Re-pull Leadfeeder for the whole period, or '
                           'report the monthly figures separately.')
    out['leadfeeder'] = lf_out

    # ---- Newsletter: re-derive rates from delivered volume ----
    nl = [s.get('newsletter', {}) for s in snaps]
    n = {'newsletters': sum(x.get('newsletters', 0) for x in nl)}
    for bucket in ('all_sends', 'initial_sends', 'resends'):
        rows = [x.get(bucket) for x in nl if x.get(bucket) and x[bucket].get('delivered')]
        d = sum(r['delivered'] for r in rows)
        if d:
            n[bucket] = {
                'sends': sum(r.get('sends', 0) for r in rows),
                'delivered': d,
                'open': round(sum(r['delivered'] * (r.get('open') or 0) for r in rows) / d, 1),
                'click': round(sum(r['delivered'] * (r.get('click') or 0) for r in rows) / d, 1),
            }
        else:
            n[bucket] = {'sends': 0, 'delivered': 0, 'open': None, 'click': None}
    n['sends'] = [s for x in nl for s in x.get('sends', [])]
    out['newsletter'] = n

    gaps = sorted({g for s in snaps for g in s.get('gaps', [])})
    out['gaps'] = gaps
    out['needs_repull'] = needs
    return out, needs


def load_period(data_dir, period_id):
    """Read a period, building it from months if no direct snapshot exists."""
    direct = read(data_dir, period_id)
    if direct:
        return direct, []
    parts = [read(data_dir, m) for m in months_in(period_id)]
    if not any(parts):
        return None, ['no data for %s' % period_id]
    missing = [m for m, p in zip(months_in(period_id), parts) if not p]
    agg, needs = aggregate(parts, period_id)
    if missing:
        needs = needs + ['missing months: %s' % ', '.join(missing)]
    return agg, needs


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    cmd, data_dir = sys.argv[1], sys.argv[2]
    if cmd == 'list':
        for i in available(data_dir):
            s = read(data_dir, i)
            print(i, '  captured', s.get('captured_at', '?'), ' gaps:', s.get('gaps') or 'none')
    elif cmd == 'show':
        print(json.dumps(read(data_dir, sys.argv[3]), indent=2, ensure_ascii=False))
    elif cmd == 'aggregate':
        ids = sys.argv[3:]
        if len(ids) == 1:
            agg, needs = load_period(data_dir, ids[0])
        else:
            agg, needs = aggregate([read(data_dir, i) for i in ids])
        print(json.dumps({'aggregate': agg, 'needs': needs}, indent=2, ensure_ascii=False))
    else:
        print(__doc__)
