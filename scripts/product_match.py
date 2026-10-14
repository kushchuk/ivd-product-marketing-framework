"""Match what marketing published to the product pages it was about - automatically.

The question it answers: "did talking about a product move commercial interest in it?"
without anyone maintaining a post-to-page mapping by hand.

The hard part: a post says "Cat. no. AG3307" and "HBsAg", while the product page is
`/product/recombinant-hbsag-antigen-ag3307`. Often they share no text at all. So three
signals are used, strongest first:

  1. CATALOGUE CODE. An exact code hit (pattern set in config/analytes.json) is
     unambiguous. Page URLs and page titles often carry the code.
  2. ANALYTE SYNONYMS. config/analytes.json maps how an analyte is written in a post
     (HBsAg, NfL, cTnI) to how it appears in a URL slug (hbsag, neurofilament,
     troponin-i). Domain vocabulary - it changes only when the company enters a new
     analyte area.
  3. NEWS-SLUG BRIDGE. News article slugs are descriptive and usually carry both the
     code and the analyte, so a post naming only a code still reaches the product
     pages through the news item that promoted it.

Anything published that matches no page is REPORTED in `unmatched`, never dropped
silently. That list is how the synonym table grows.

Interest = identified companies (reverse-IP data) on the matched product and category
pages. Rows can share pages, so rows never sum.

Usage:
    python product_match.py <snapshot_dir> <period_id> [<period_id> ...]
"""
import sys
import os
import re
import json

_CFG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config', 'analytes.json')
with open(_CFG_PATH, encoding='utf-8') as _f:
    _CFG = json.load(_f)

CAT_RE = re.compile(_CFG['catalogue_code_pattern'])
# analyte -> (how it may be written in a post, how it appears in a URL slug)
ANALYTES = {k: (v['mentions'], v['slugs']) for k, v in _CFG['analytes'].items()}
PRODUCT_TYPES = tuple(_CFG['product_post_types'])


def cat_numbers(text):
    """Catalogue codes mentioned in a piece of text, upper-cased."""
    return {m.upper() for m in CAT_RE.findall((text or '').upper())}


def has_term(term, text):
    """Whole-token match: the term may not sit inside a longer word.

    Plain substring matching is the classic bug here: 'nfl' is inside 'influenza' and
    'inflammation', 'fbp' is inside 'igfbp'. A substring matcher silently credits those
    pages to the wrong analyte and inflates its row - the numbers look plausible, so
    nobody notices.
    """
    return re.search(r'(?<![a-z])' + re.escape(term) + r'(?![a-z])', text) is not None


def analytes_in(text):
    """Analyte names a piece of text mentions."""
    t = (text or '').lower()
    return {name for name, (mentions, _) in ANALYTES.items()
            if any(has_term(m, t) for m in mentions)}


def page_matches(page, cats, analyte_names, title=''):
    """Does this page belong to any of these catalogue codes or analytes?"""
    hay = (page + ' ' + (title or '')).lower()
    if cats & cat_numbers(hay):
        return True
    return any(has_term(slug, hay) for name in analyte_names for slug in ANALYTES[name][1])


def topics_from(snapshot):
    """Every product-related thing published in this period, with what it was about.

    Sources: LinkedIn posts of a product type, and news pages whose slug carries a cat
    number or analyte (the news-slug bridge).
    """
    topics = []
    for p in (snapshot.get('linkedin', {}).get('top_posts') or []):
        if p.get('type') not in PRODUCT_TYPES:
            continue
        txt = (p.get('summary') or '') + ' ' + (p.get('text') or '')
        cats, ans = cat_numbers(txt), analytes_in(txt)
        if not cats and not ans:
            continue
        topics.append({'source': 'LinkedIn post', 'date': p.get('date'),
                       'label': (p.get('summary') or '')[:70], 'cats': sorted(cats),
                       'analytes': sorted(ans), 'impressions': p.get('impressions'),
                       'reactions': p.get('reactions')})
    for n in (snapshot.get('leadfeeder', {}).get('top_news_pages') or []):
        slug = (n.get('page') or '').replace('-', ' ')
        txt = slug + ' ' + (n.get('title') or '')
        cats, ans = cat_numbers(txt), analytes_in(txt)
        if not cats and not ans:
            continue
        topics.append({'source': 'News item', 'date': None, 'page': n.get('page'),
                       'label': (n.get('title') or n.get('page') or '')[:70],
                       'cats': sorted(cats), 'analytes': sorted(ans),
                       'companies': n.get('companies')})
    return topics


def published_topics(snapshot, previous):
    """What was PUBLISHED in this period, as opposed to what was merely still being read.

    LinkedIn posts carry their own date, so they count in their period. News pages do not:
    reverse-IP data lists a news item for as long as people visit it, often months after
    it went out. Counting every visited news item as "published this period" smears one
    publication across many periods and hides the lag between publishing and interest.
    So a news item counts only in the first period it appears, i.e. when it was not
    already listed in the previous period of the same granularity.
    """
    seen = {n.get('page') for n in ((previous or {}).get('leadfeeder', {}).get('top_news_pages') or [])}
    return [t for t in topics_from(snapshot) if t['source'] != 'News item' or t.get('page') not in seen]


def merge_topics(topics):
    """One group per analyte — never per combination of analytes.

    A single post often mentions several analytes ("HIV, HBV, HCV" in the brochure
    post). Grouping on the whole set produced composite rows like
    "CRP, IL-6, neurofilament light, procalcitonin", which are meaningless. Each
    analyte gets its own row; a post contributes to every analyte it names.
    """
    groups = {}
    for t in topics:
        keys = t['analytes'] or t['cats']
        for k in keys:
            g = groups.setdefault(k, {'analytes': [k] if k in ANALYTES else [],
                                      'cats': [] if k in ANALYTES else [k],
                                      'items': []})
            if k in ANALYTES:
                g['cats'] = sorted(set(g['cats']) | set(t['cats']))
            g['items'].append(t)
    return list(groups.values())


def interest(snapshot, cats, analyte_names):
    """Identified companies on pages belonging to these cat numbers / analytes."""
    total, pages = 0, []
    lf = snapshot.get('leadfeeder', {})
    for field in ('top_product_pages', 'top_category_pages'):
        for row in (lf.get(field) or []):
            if page_matches(row.get('page', ''), cats, analyte_names, row.get('title', '')):
                pages.append({'page': row['page'], 'companies': row.get('companies', 0)})
                total += row.get('companies', 0)
    return total, sorted(pages, key=lambda r: -r['companies'])[:6]


def build(snap_dir, period_ids):
    """A product-focus block per period, plus the topic-by-period interest table."""
    import snapshot as S
    snaps = {}
    for pid in period_ids:
        s, _ = S.load_period(snap_dir, pid)
        if s:
            snaps[pid] = s
    if not snaps:
        return {'error': 'no snapshots'}

    all_topics = merge_topics([t for s in snaps.values() for t in topics_from(s)])
    rows = []
    for g in all_topics:
        cats, ans = set(g['cats']), set(g['analytes'])
        by_period = {}
        for pid, s in snaps.items():
            n, pages = interest(s, cats, ans)
            by_period[pid] = n
        label = ', '.join(g['analytes']) or ', '.join(g['cats'])
        published_in = sorted({p for p, s in snaps.items()
                               for t in published_topics(s, snaps.get(S.previous_comparable(p)))
                               if (set(t['analytes']) or set(t['cats'])) & (ans or cats)})
        if not any(by_period.values()):
            continue
        rows.append({'topic': label, 'cats': g['cats'], 'analytes': g['analytes'],
                     'published_in': published_in, 'by_period': by_period,
                     'peak': max(by_period, key=lambda k: by_period[k]),
                     'items': [{'source': i['source'], 'date': i.get('date'),
                                'label': i['label']} for i in g['items']][:4]})
    rows.sort(key=lambda r: -max(r['by_period'].values()))

    # what we published about but could not match to any page — how the table grows
    unmatched = []
    for pid, s in snaps.items():
        for t in topics_from(s):
            cats, ans = set(t['cats']), set(t['analytes'])
            if not interest(s, cats, ans)[0]:
                unmatched.append({'period': pid, 'label': t['label'],
                                  'cats': t['cats'], 'analytes': t['analytes']})

    per_period = {}
    for pid, s in snaps.items():
        li = s.get('linkedin', {})
        prod_posts = [p for p in (li.get('top_posts') or []) if p.get('type') in PRODUCT_TYPES]
        lf = s.get('leadfeeder', {})
        per_period[pid] = {
            'product_posts': len(prod_posts),
            'product_post_impressions': sum(p.get('impressions') or 0 for p in prod_posts),
            'product_post_reactions': sum(p.get('reactions') or 0 for p in prod_posts),
            'total_posts': li.get('posts'),
            'companies_on_product_pages': next(
                (x['companies'] for x in (lf.get('sections') or []) if x.get('section') == 'product'), None),
            'companies_on_category_pages': next(
                (x['companies'] for x in (lf.get('sections') or []) if x.get('section') == 't'), None),
            'download_events': lf.get('download_events'),
            'companies_downloading': lf.get('companies_downloading'),
        }
    return {'periods': list(snaps), 'per_period': per_period,
            'topics': rows, 'unmatched': unmatched}


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    print(json.dumps(build(sys.argv[1], sys.argv[2:]), indent=2, ensure_ascii=False))
