"""Generate the synthetic sample store that the demo dashboard runs on.

EVERYTHING THIS SCRIPT PRODUCES IS FICTIONAL. The company, its domain, catalogue codes,
posts, newsletters and every number are invented. Analyte names (troponin I, HBsAg...)
are real, generic biomarker names, kept so the product logic reads naturally.

What the data is designed to reproduce - the PATTERNS seen in real in-house work, at
invented volumes:

  * Publishing moves interest sharply in new or small product lines (HBsAg and GFAP
    launches, an influenza brochure) and barely moves an established line (CRP moves
    with the season, not with what is published about it).
  * Timing is loose: the HIV news item peaks a month AFTER it is published.
  * Seasonality: a summer and a December dip.
  * Data-quality traps, so the dashboard and docs can show how they are handled:
      - a month where follower data was never captured (cannot be recovered later)
      - a month where Search Console is missing days (compare per day, not totals)
      - two months of bot traffic inflating Direct sessions
      - patient searches inflating product-page impressions with ~zero clicks
      - newsletter resends, a batch-split send, an internal test send, and a
        "reminder" that LOOKS like a resend but is not
  * Quarter files carry distinct-company counts "re-pulled" over the whole quarter,
    alongside what naive summing of the months would have said.

Deterministic: same seed, same output.

Usage:
    python generate_sample_data.py [<out_dir>]        default: data/sample
"""
import os
import sys
import csv
import json
import math
import random
import calendar

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import snapshot as S             # noqa: E402
import detect_resends as NL      # noqa: E402

RNG = random.Random(20260101)
MONTHS = ['2025-%02d' % m for m in range(1, 13)] + ['2026-%02d' % m for m in range(1, 7)]
QUARTERS = ['2025-Q1', '2025-Q2', '2025-Q3', '2025-Q4', '2026-Q1', '2026-Q2']
SEASON = {1: .95, 2: 1.0, 3: 1.05, 4: 1.0, 5: 1.02, 6: .94, 7: .85, 8: .86, 9: 1.04, 10: 1.1, 11: 1.05, 12: .72}
DOMAIN = '[domain]'               # the real domain is deliberately blurred
BRAND = '[brand]'


def noise(p=0.06):
    return 1 + RNG.uniform(-p, p)


def trend(i):
    return 1 + 0.012 * i


def mnum(mid):
    return int(mid[5:7])


def days(mid):
    y, m = map(int, mid.split('-'))
    return calendar.monthrange(y, m)[1]


# --------------------------------------------------------------------------- catalogue
# area -> pages: (slug, title, share of the area's companies, launch month or None)
# Codes follow the fictional pattern XX0000. Weights sum above 1 on purpose: one company
# can open several pages of the same area.
CATALOGUE = {
    'cardiac troponin I': [
        ('cardiac-troponin-i-monoclonal-antibody-ct1021', 'Cardiac troponin I monoclonal antibody CT1021', .52, None),
        ('cardiac-troponin-i-monoclonal-antibody-ct1034', 'Cardiac troponin I monoclonal antibody CT1034', .38, None),
        ('troponin-i-recombinant-antigen-ag1102', 'Troponin I recombinant antigen AG1102', .21, None),
        ('troponin-i-native-antigen-ag1110', 'Troponin I native antigen AG1110', .12, None)],
    'NT-proBNP': [
        ('nt-probnp-monoclonal-antibody-nb2015', 'NT-proBNP monoclonal antibody NB2015', .6, None),
        ('nt-probnp-recombinant-antigen-ag2040', 'NT-proBNP recombinant antigen AG2040', .45, None)],
    'CRP': [
        ('c-reactive-protein-monoclonal-antibody-cr2201', 'C-reactive protein monoclonal antibody CR2201', .7, None),
        ('c-reactive-protein-native-antigen-ag2210', 'C-reactive protein native antigen AG2210', .4, None)],
    'procalcitonin': [
        ('procalcitonin-monoclonal-antibody-pc2301', 'Procalcitonin monoclonal antibody PC2301', .75, None),
        ('procalcitonin-recombinant-antigen-ag2330', 'Procalcitonin recombinant antigen AG2330', .35, None)],
    'D-dimer': [
        ('d-dimer-monoclonal-antibody-dd2401', 'D-dimer monoclonal antibody DD2401', .8, None),
        ('d-dimer-antigen-ag2420', 'D-dimer antigen AG2420', .3, None)],
    'TSH': [
        ('tsh-monoclonal-antibody-th2501', 'TSH monoclonal antibody TH2501', .7, None),
        ('tsh-native-antigen-ag2510', 'TSH native antigen AG2510', .4, None)],
    'neurofilament light': [
        ('neurofilament-light-monoclonal-antibody-nf3101', 'Neurofilament light monoclonal antibody NF3101', .7, None),
        ('neurofilament-light-recombinant-antigen-ag3120', 'Neurofilament light recombinant antigen AG3120', .45, None)],
    'GFAP': [
        ('gfap-monoclonal-antibody-gf3201', 'GFAP monoclonal antibody GF3201', .6, None),
        ('gfap-recombinant-antigen-ag3215', 'GFAP recombinant antigen AG3215', .65, '2026-03')],
    'IL-6': [
        ('interleukin-6-monoclonal-antibody-il3401', 'Interleukin-6 monoclonal antibody IL3401', .85, None),
        ('interleukin-6-recombinant-antigen-ag3410', 'Interleukin-6 recombinant antigen AG3410', .3, None)],
    'HBsAg': [
        ('recombinant-hbsag-antigen-ag3307', 'Recombinant HBsAg antigen AG3307', .8, '2025-11'),
        ('hbsag-monoclonal-antibody-hb3310', 'HBsAg monoclonal antibody HB3310', .4, '2025-11')],
    'HCV': [
        ('hcv-core-recombinant-antigen-ag3501', 'HCV core recombinant antigen AG3501', .8, None),
        ('hcv-ns3-recombinant-antigen-ag3510', 'HCV NS3 recombinant antigen AG3510', .35, None)],
    'HIV': [
        ('hiv-1-p24-monoclonal-antibody-hv3601', 'HIV-1 p24 monoclonal antibody HV3601', .7, None),
        ('hiv-1-gp41-recombinant-antigen-ag3620', 'HIV-1 gp41 recombinant antigen AG3620', .45, None)],
    'influenza': [
        ('influenza-a-nucleoprotein-monoclonal-antibody-fl3701', 'Influenza A nucleoprotein monoclonal antibody FL3701', .7, None),
        ('influenza-b-nucleoprotein-monoclonal-antibody-fl3720', 'Influenza B nucleoprotein monoclonal antibody FL3720', .45, None)],
}
OTHER_PAGES = [  # product pages that belong to no analyte area (realistic noise)
    ('goat-anti-mouse-igg-secondary-antibody-sa1001', 'Goat anti-mouse IgG secondary antibody SA1001', 22),
    ('blocking-reagent-for-immunoassays-br1010', 'Blocking reagent for immunoassays BR1010', 15),
    ('stabilised-human-serum-matrix-sm1020', 'Stabilised human serum matrix SM1020', 11),
]
CATEGORY_PAGES = [('/category/monoclonal-antibodies', .30),
                  ('/category/recombinant-antigens', .22),
                  ('/category/native-antigens', .12),
                  ('/category/infectious-disease-markers', .14)]


def area_interest(area, i, mid):
    """Distinct identified companies on an area's pages in one month."""
    m, s = mnum(mid), SEASON[mnum(mid)]
    base = {'CRP': 138, 'NT-proBNP': 64, 'cardiac troponin I': 44, 'procalcitonin': 39,
            'D-dimer': 31, 'TSH': 26, 'IL-6': 11, 'HCV': 10}
    if area in base:                                          # established: only the season moves it
        return round(base[area] * s * noise(.06))
    if area == 'neurofilament light':                         # small, growing steadily
        bump = 1.22 if mid in ('2025-06', '2026-05') else 1
        return round((13 + .6 * i) * s * bump * noise(.08))
    if area == 'HIV':                                         # news Feb 2026, peak a month later
        lift = {'2026-02': 1.15, '2026-03': 2.5, '2026-04': 1.6, '2026-05': 1.25}.get(mid, 1)
        return round(12 * s * lift * noise(.08))
    if area == 'HBsAg':                                       # launched Nov 2025
        seq = {'2025-11': 19, '2025-12': 12, '2026-01': 10, '2026-02': 9}
        if mid < '2025-11':
            return 0
        return round(seq.get(mid, 8) * noise(.1)) if mid in seq else round(8 * s * noise(.1))
    if area == 'GFAP':                                        # new antigen Mar 2026
        seq = {'2026-03': 24, '2026-04': 15, '2026-05': 13, '2026-06': 12}
        return round(seq[mid] * noise(.08)) if mid in seq else round(4 * s * noise(.2))
    if area == 'influenza':                                   # brochure Jan 2026 + winter season
        seq = {'2026-01': 34, '2026-02': 17}
        if mid in seq:
            return round(seq[mid] * noise(.06))
        winter = 1.5 if m in (11, 12, 1, 2) else 1
        return round(6 * winter * noise(.15))
    raise KeyError(area)


# --------------------------------------------------------------------------- publishing plan
# month -> list of (type, summary, text). Product posts name the analyte and/or the code.
PLAN = {
    '2025-05': [('Product / science education', 'Choosing antibody pairs for high-sensitivity CRP assays',
                 'C-reactive protein (CRP) assay design: how epitope choice affects sensitivity. Featuring CR2201 and AG2210.')],
    '2025-06': [('Product / science education', 'Neurofilament light: what assay developers ask us most',
                 'NfL is moving from research into clinical assays. Our application team answers the five most common questions.')],
    '2025-09': [('Product / science education', 'NT-proBNP calibrator material: native or recombinant?',
                 'NT-proBNP calibrators: when a recombinant antigen is the better choice. See AG2040.'),
                ('Product / science education', 'Webinar: designing a CRP assay from scratch',
                 'Join our webinar on CRP assay development, from antibody screening to calibration.')],
    '2025-11': [('Product launch', 'New: recombinant HBsAg antigen for hepatitis B assays',
                 'Introducing AG3307, a recombinant HBsAg antigen for hepatitis B immunoassays, with matching antibody HB3310.')],
    '2026-01': [('Product / science education', 'New brochure: respiratory infection markers',
                 'Our new influenza and respiratory panel brochure covers influenza A and B nucleoprotein antibodies FL3701 and FL3720.')],
    '2026-02': [('Product / science education', 'HIV-1 p24 detection in fourth-generation assays',
                 'How HIV p24 antigen detection shortens the diagnostic window. Featuring HV3601.')],
    '2026-03': [('Product launch', 'New: recombinant GFAP antigen for brain-injury assays',
                 'Launching AG3215, a recombinant GFAP antigen for traumatic brain injury assays.')],
    '2026-04': [('Product / science education', 'CRP antigen stability in calibrators',
                 'Stability data for the C-reactive protein antigen AG2210 in calibrator matrices.')],
    '2026-05': [('Product / science education', 'Neurofilament light assay roundtable recap',
                 'Highlights from our NfL roundtable with assay developers.')],
}
NEWS = {  # news items: month published -> (slug, title, initial companies)
    '2025-04': ('new-application-laboratory-opens', 'New application laboratory opens', 46),
    '2025-09': ('quality-certification-renewed', 'Quality management certification renewed', 28),
    '2025-11': ('new-recombinant-hbsag-antigen-ag3307', 'New recombinant HBsAg antigen AG3307', 24),
    '2026-01': ('influenza-respiratory-panel-brochure', 'New influenza and respiratory panel brochure', 21),
    '2026-02': ('hiv-1-p24-antibody-application-note', 'Application note: HIV-1 p24 antibody in fourth-generation assays', 15),
    '2026-03': ('new-recombinant-gfap-antigen-ag3215', 'New recombinant GFAP antigen AG3215', 26),
}
FILLER = {
    'Team / people news': ['Meet our new application scientist', 'Welcoming two new team members in R&D',
                           'A day in the life of our production team', 'Our customer support team, behind the scenes'],
    'Culture / seasonal': ['Team day out', 'Behind the scenes in our laboratory'],   # month-specific ones in SEASONAL
    'Events / trade fairs': ['Meet us at the European lab medicine congress', 'See you at the annual clinical lab congress',
                             'Thank you for visiting our booth', 'Poster presentation at the congress'],
}
EVENT_MONTHS = {'2025-05': 'European lab medicine congress', '2025-07': 'Annual clinical lab congress (US)',
                '2026-05': 'European lab medicine congress'}
SEASONAL = {1: 'Happy new year from the team', 3: 'Celebrating International Women\'s Day',
            6: 'Summer greetings from the team', 7: 'Summer greetings from the team',
            12: 'Season\'s greetings'}
TYPE_MODEL = {  # mean impressions, reactions per impression
    'Team / people news': (830, .034), 'Culture / seasonal': (700, .026), 'Events / trade fairs': (760, .020),
    'Product / science education': (690, .019), 'Product launch': (650, .013)}


def make_posts(mid, i):
    posts = [dict(type=t, summary=su, text=tx) for t, su, tx in PLAN.get(mid, [])]
    n = RNG.choice([4, 5, 5, 6, 6, 7])
    if mid in EVENT_MONTHS:
        posts.append(dict(type='Events / trade fairs', summary=FILLER['Events / trade fairs'][0 if '05' in mid else 1],
                          text='Visit our booth at the %s.' % EVENT_MONTHS[mid]))
    pool = ['Team / people news'] * 3 + ['Culture / seasonal'] * 2 + ['Product / science education']
    while len(posts) < n:
        t = RNG.choice(pool)
        if t == 'Culture / seasonal' and mnum(mid) in SEASONAL and not any(p['summary'] == SEASONAL[mnum(mid)] for p in posts):
            posts.append(dict(type=t, summary=SEASONAL[mnum(mid)], text=''))
        elif t == 'Product / science education':
            posts.append(dict(type=t, summary='Assay development tip of the month', text='Practical tips on blocking and matrix effects in immunoassays.'))
        else:
            used = {p['summary'] for p in posts}
            posts.append(dict(type=t, summary=RNG.choice([x for x in FILLER[t] if x not in used] or FILLER[t]), text=''))
    out = []
    for p in posts:
        mean, rate = TYPE_MODEL[p['type']]
        impr = round(mean * trend(i) * noise(.25))
        reac = max(1, round(impr * rate * noise(.3)))
        com = RNG.choice([0, 0, 0, 1, 1, 2])
        sh = max(0, round(impr * .004 * noise(.6)))
        out.append({'date': '%s-%02d' % (mid, RNG.randint(2, 27)), 'summary': p['summary'],
                    'reactions': reac, 'comments': com, 'shares': sh, 'impressions': impr,
                    'reach': round(impr * .61 * noise(.05)), 'type': p['type'],
                    'engagement_rate': round((reac + com + sh) / impr * 100, 2), 'text': p['text']})
    return sorted(out, key=lambda p: p['date'])


def linkedin_block(mid, i, followers):
    posts = make_posts(mid, i)
    tot = {k: sum(p[k] for p in posts) for k in ('reactions', 'comments', 'shares', 'impressions', 'reach')}
    eng = tot['reactions'] + tot['comments'] + tot['shares']
    by = {}
    for p in posts:
        b = by.setdefault(p['type'], {'type': p['type'], 'posts': 0, 'reactions': 0, 'impressions': 0, 'engagements': 0})
        b['posts'] += 1
        b['reactions'] += p['reactions']
        b['impressions'] += p['impressions']
        b['engagements'] += p['reactions'] + p['comments'] + p['shares']
    by_type = [dict(b, avg_reactions=round(b['reactions'] / b['posts'], 1),
                    avg_impressions=round(b['impressions'] / b['posts']),
                    engagement_rate=round(b['engagements'] / b['impressions'] * 100, 2)) for b in by.values()]
    gained = round(46 * trend(i) * SEASON[mnum(mid)] * noise(.15))
    followers['total'] += gained
    captured = mid != '2025-08'                       # the month nobody captured
    return {'posts': len(posts), **tot, 'engagements': eng,
            'engagement_rate': round(eng / tot['impressions'] * 100, 2),
            'reactions_per_post': round(tot['reactions'] / len(posts), 1),
            'impressions_per_post': round(tot['impressions'] / len(posts)),
            'followers_gained': gained if captured else None,
            'followers_total': followers['total'] if captured else None,
            'by_type': sorted(by_type, key=lambda b: -b['avg_impressions']),
            'top_posts': posts}


# --------------------------------------------------------------------------- leadfeeder
def news_companies(mid):
    rows = []
    for pm, (slug, title, n0) in NEWS.items():
        if pm > mid:
            continue
        age = MONTHS.index(mid) - MONTHS.index(pm)
        decay = .78 if 'application-laboratory' in slug or 'certification' in slug else .45   # corporate news lingers
        if slug.startswith('hiv') and age == 1:
            decay = 1.3                                                                      # the late peak
        c = round(n0 * (decay ** age) * noise(.1))
        if c >= 2:
            rows.append({'page': '/news/' + slug, 'companies': c, 'title': title})
    return sorted(rows, key=lambda r: -r['companies'])


def leadfeeder_block(mid, i, interest):
    s = SEASON[mnum(mid)]
    companies = round(430 * s * trend(i) * noise(.05))
    pages = []
    for area, plist in CATALOGUE.items():
        for slug, title, w, launch in plist:
            if launch and mid < launch:
                continue
            c = round(interest[area] * w * noise(.08))
            if c > 0:
                pages.append({'page': '/product/' + slug, 'companies': c, 'title': title})
    for slug, title, base in OTHER_PAGES:
        pages.append({'page': '/product/' + slug, 'companies': round(base * s * noise(.12)), 'title': title})
    on_product = round(companies * .52 * noise(.03))
    downloads = round(companies * .27 * noise(.05))
    files = [('Product_catalogue_%s.pdf' % mid[:4], .32), ('Application_note_CRP_assay_design.pdf', .14),
             ('Application_note_NT-proBNP_calibrators.pdf', .09), ('Antibody_pair_selection_guide.pdf', .08)]
    if mid >= '2026-01':
        files.append(('Influenza_respiratory_panel_brochure.pdf', .16 if mid == '2026-01' else .05))
    if mid >= '2025-11':
        files.append(('Datasheet_AG3307_HBsAg.pdf', .1 if mid == '2025-11' else .03))
    if mid >= '2026-03':
        files.append(('Datasheet_AG3215_GFAP.pdf', .11 if mid == '2026-03' else .04))
    top_dl = [{'file': f, 'companies': max(1, round(downloads * w * noise(.1))),
               'downloads': max(1, round(downloads * w * 1.9 * noise(.12)))} for f, w in files]
    return {
        'visits': round(companies * 3.4 * noise(.05)),
        'companies': companies,
        'companies_downloading': downloads,
        'companies_contact': round(companies * .16 * noise(.08)),
        'companies_form': round(companies * .19 * noise(.08)),
        'download_events': sum(d['downloads'] for d in top_dl) + round(downloads * .4),
        'distinct_files': 30 + len(files) * 4,
        'monthly': [{'month': mid, 'visits': None, 'companies': companies}],
        'sections': sorted([{'section': 'home', 'companies': round(companies * .58)},
                            {'section': 'product', 'companies': on_product},
                            {'section': 't', 'companies': round(companies * .33 * noise(.04))},
                            {'section': 'resources', 'companies': round(companies * .25 * noise(.05))},
                            {'section': 'news', 'companies': round(companies * .19 * noise(.06))},
                            {'section': 'contact', 'companies': round(companies * .14 * noise(.06))}],
                           key=lambda r: -r['companies']),
        'top_product_pages': sorted(pages, key=lambda r: -r['companies']),
        'top_category_pages': [{'page': p, 'companies': round(companies * w * noise(.06))} for p, w in CATEGORY_PAGES],
        'top_news_pages': news_companies(mid),
        'top_resource_pages': [],
        'top_downloads': sorted(top_dl, key=lambda d: -d['downloads']),
        'downloads_by_area': downloads_by_area(mid, interest),
    }


LAUNCHES = {'HBsAg': '2025-11', 'influenza': '2026-01', 'HIV': '2026-02', 'GFAP': '2026-03'}


def downloads_by_area(mid, interest):
    """Distinct companies downloading a product area's documents (datasheets, notes).

    Uses its own seeded generator so adding it does not shift any other sample number.
    A promoted area gets a datasheet/brochure bump in its promotion month.
    """
    r = random.Random('downloads-' + mid)
    rows = []
    for area, v in interest.items():
        if not v:
            continue
        bump = 1.7 if LAUNCHES.get(area) == mid else 1
        rows.append({'area': area, 'companies': max(0, round(v * .22 * bump * (1 + r.uniform(-.12, .12))))})
    return sorted(rows, key=lambda x: -x['companies'])


# --------------------------------------------------------------------------- website, search, awareness
SEARCH_BASE = {  # product-page impressions per day, click-through rate %, average position
    'CRP': (170, 1.5, 17), 'NT-proBNP': (120, 1.4, 19), 'cardiac troponin I': (95, 1.1, 24),
    'procalcitonin': (70, 1.3, 21), 'D-dimer': (60, 1.0, 26), 'TSH': (50, 1.0, 27),
    'neurofilament light': (40, 1.6, 15), 'GFAP': (15, 1.3, 22), 'IL-6': (25, 1.1, 28),
    'HBsAg': (0, 1.2, 30), 'HCV': (20, 1.0, 31), 'HIV': (30, 1.1, 27), 'influenza': (25, 1.2, 25)}
AI_SOURCES = [('chatgpt.com', .55), ('perplexity.ai', .18), ('gemini.google.com', .1),
              ('copilot.microsoft.com', .1), ('claude.ai', .07)]


def ai_sessions(i):
    return round(4 * (1.18 ** i) * noise(.12))


def website_block(mid, i, has_newsletter):
    s = SEASON[mnum(mid)]
    human = round(2600 * s * trend(i) * noise(.04))
    bots = {'2025-11': 2150, '2025-12': 1820}.get(mid, 0)
    ai = ai_sessions(i)
    views = round(human * 2.25 * noise(.03)) + bots
    fd = round(human * .105 * noise(.06))
    ch = {'Organic Search': .42, 'Direct': .31, 'Referral': .07, 'Email': .05 if has_newsletter else .01,
          'Paid Search': .02, 'Organic Social': .025, 'Unassigned': .03}
    channels = []
    for name, sh in ch.items():
        n = round(human * sh) + (bots if name == 'Direct' else 0)
        er = 5.0 if (name == 'Direct' and bots) else {'Email': 92, 'Organic Search': 84, 'Direct': 79}.get(name, 72)
        channels.append({'channel': name, 'sessions': n, 'engagement_rate': float(er), 'key_events': round(n * .9)})
    channels.append({'channel': 'AI assistants (by source)', 'sessions': ai, 'engagement_rate': 76.0, 'key_events': round(ai * 1.2)})
    total = sum(c['sessions'] for c in channels)
    for c in channels:
        c['share'] = round(c['sessions'] / total * 100, 1)
    engaged = round((total - bots) * .82 + bots * .05)
    return {
        'sessions': total, 'totalUsers': round(total * .86), 'newUsers': round(total * .58),
        'engagedSessions': engaged, 'keyEvents': round(human * 1.9),
        'engagement_rate': round(engaged / total * 100, 1),
        'channels': sorted(channels, key=lambda c: -c['sessions']),
        'events': {'page_view': views, 'form_submit': round(human * .31 * noise(.05)),
                   'form_start': round(human * .48 * noise(.05)), 'file_download': fd,
                   'view_item': round(human * .55 * noise(.05)), 'contact_page': round(human * .1 * noise(.08))},
        'total_views': views,
    }, ai


def search_block(mid, i, interest):
    d_in = days(mid)
    d_cov = 19 if mid == '2025-09' else d_in               # provider-side gap
    groups, pages = [], []
    for area, (ipd, ctr, pos) in SEARCH_BASE.items():
        if area == 'HBsAg':
            ipd = 0 if mid < '2025-11' else 30
        if area == 'GFAP' and mid >= '2026-03':
            ipd = 45
        if area == 'influenza':
            ipd = 70 if mid == '2026-01' else (45 if mnum(mid) in (11, 12, 1, 2) else 25)
        patient = area in ('TSH', 'D-dimer') and mid >= '2026-05'      # patient searches, ~no clicks
        impr = round(ipd * d_cov * trend(i) * noise(.08))
        clicks = round(impr * ctr / 100 * noise(.12))
        p = pos * noise(.05)
        if patient:
            extra = round(impr * 3.6)
            impr += extra
            clicks += round(extra * .0004)
            p = (p * (impr - extra) + 7.5 * extra) / impr
        if not impr:
            continue
        n_pages = len([1 for pl in CATALOGUE[area] if not (pl[3] and mid < pl[3])])
        groups.append({'group': area, 'clicks': clicks, 'impressions': impr,
                       'ctr': round(clicks / impr * 100, 2), 'position': round(p, 1), 'pages': n_pages})
        for slug, title, w, launch in CATALOGUE[area]:
            if launch and mid < launch:
                continue
            pages.append({'page': '/product/' + slug, 'title': title, 'host': 'www.' + DOMAIN,
                          'clicks': round(clicks * w / 1.1), 'impressions': round(impr * w / 1.1),
                          'position': round(p * noise(.1), 1)})
    gc = sum(g['clicks'] for g in groups)
    gi = sum(g['impressions'] for g in groups)
    pc, pi = round(gc * 1.18), round(gi * 1.16)                   # pages outside analyte areas too
    gpos = sum(g['position'] * g['impressions'] for g in groups) / gi
    all_clicks = round(pc / .38 * noise(.03))
    all_impr = round(pi / .31 * noise(.03))
    q_clicks = round(all_clicks * .32)                             # clicks on queries Google reports
    brand_clicks = round(q_clicks * .82 * noise(.04))
    bq = [(BRAND, .46), (BRAND + ' antibodies', .14), (BRAND + ' antigens', .1), (BRAND + ' catalogue', .08),
          (BRAND + ' datasheet', .07), (BRAND + ' shop', .06)]
    return {
        'source': 'Google Search Console (domain property), synthetic',
        'days_covered': d_cov, 'days_in_period': d_in, 'partial': d_cov < d_in,
        'clicks': all_clicks, 'impressions': all_impr,
        'ctr': round(all_clicks / all_impr * 100, 2), 'position': round(gpos * .7, 1),
        'product_pages': {'clicks': pc, 'impressions': pi, 'ctr': round(pc / pi * 100, 2),
                          'position': round(gpos, 1), 'pages_appearing': 96 + 2 * i, 'pages_clicked': 38 + i},
        'all_by_host': [{'host': 'www.' + DOMAIN, 'clicks': round(all_clicks * .78), 'impressions': round(all_impr * .78), 'pages': 236 + 2 * i},
                        {'host': DOMAIN, 'clicks': round(all_clicks * .22), 'impressions': round(all_impr * .22), 'pages': 85}],
        'by_group': sorted(groups, key=lambda g: -g['clicks']),
        'top_product_pages': sorted(pages, key=lambda r: -r['clicks'])[:25],
        'brand': {'clicks': brand_clicks, 'impressions': round(brand_clicks * 7.4),
                  'queries': len(bq), 'query_clicks': q_clicks,
                  'top_queries': [{'query': q, 'clicks': round(brand_clicks * w), 'impressions': round(brand_clicks * w * 7.4)} for q, w in bq],
                  'rule': 'queries containing the brand name; rows with >=1 click or >=5 impressions',
                  'share_of_query_clicks': round(brand_clicks / q_clicks * 100, 1)},
    }


def awareness_block(ai, website, interest):
    by_src = [{'source': s, 'sessions': round(ai * w), 'engaged': round(ai * w * .76)} for s, w in AI_SOURCES]
    pv = round(website['total_views'] * .27) if website['sessions'] < 5000 else round((website['total_views'] - 1800) * .27)
    tot_int = sum(interest.values()) or 1
    return {'ai_sessions': ai, 'ai_engaged_sessions': round(ai * .76), 'ai_by_source': by_src,
            'ai_rule': 'GA4 session source matching known AI assistants (chatgpt, perplexity, gemini, copilot, claude.ai, ...)',
            'product_page_views': pv,
            'product_views_by_group': sorted(({'group': a, 'views': round(pv * .8 * v / tot_int)}
                                              for a, v in interest.items() if v), key=lambda g: -g['views'])}


# --------------------------------------------------------------------------- newsletter export
NL_PLAN = {  # month -> (subject, round-up?, resend?)
    '2025-01': ('Monthly round-up: new year, new catalogue', True, False),
    '2025-02': ('Antibody pair selection guide now available', False, True),
    '2025-03': ('Monthly round-up: spring congress season', True, False),
    '2025-04': ('Our new application laboratory is open', False, True),
    '2025-05': ('Meet us at the European lab medicine congress', False, False),
    '2025-06': ('Monthly round-up: NfL, team news and summer hours', True, True),
    '2025-08': ('After the congress: highlights and new application notes', False, False),
    '2025-09': ('Monthly round-up: NT-proBNP calibrators and team news', True, True),
    '2025-10': ('Webinar invitation: designing a CRP assay', False, False),
    '2025-11': ('New: recombinant HBsAg antigen AG3307', False, True),
    '2025-12': ('Season\'s greetings and our holiday schedule', True, False),
    '2026-01': ('New brochure: respiratory infection markers', False, True),
    '2026-02': ('Monthly round-up: HIV p24 application note and team news', True, True),
    '2026-03': ('New: recombinant GFAP antigen AG3215', False, True),
    '2026-04': ('Monthly round-up: CRP antigen stability data', True, False),
    '2026-05': ('Meet us at the European lab medicine congress', False, True),
    '2026-06': ('Monthly round-up: NfL roundtable recap and summer hours', True, True),
}


def write_newsletter_export(path):
    rows, lst = [], 2380
    for i, mid in enumerate(MONTHS):
        lst = round(lst * 1.012 + RNG.randint(5, 25))
        if mid not in NL_PLAN:                                   # July 2025: nothing sent - a real result
            continue
        subj, roundup, resend = NL_PLAN[mid]
        day = RNG.randint(8, 15)
        op = RNG.uniform(40, 46) if roundup else RNG.uniform(31, 37)
        cl = RNG.uniform(14, 22) if roundup else RNG.uniform(7, 13)
        if mid == '2025-03':                                     # one send split into 3 batches
            for part in (800, 800, lst - 1600):
                rows.append([f'{mid}-{day:02d}', subj, part, round(op * noise(.03), 1), round(cl * noise(.05), 1), 'Sent'])
        else:
            rows.append([f'{mid}-{day:02d}', subj, lst, round(op, 1), round(cl, 1), 'Sent'])
        if mid == '2025-10':                                     # LOOKS like a resend, is not: full list again
            rows.append([f'{mid}-{day + 7:02d}', 'Reminder: webinar on designing a CRP assay', lst,
                         round(RNG.uniform(24, 28), 1), round(RNG.uniform(5, 8), 1), 'Sent'])
        if resend:
            non_open = lst * (1 - op / 100)
            rows.append([f'{mid}-{day + 7:02d}', subj, round(non_open * (1 + RNG.uniform(-.012, .012))),
                         round(RNG.uniform(15, 24), 1), round(RNG.uniform(4, 9), 1), 'Sent'])
        if mid == '2025-06':                                     # internal test that must be excluded
            rows.append([f'{mid}-{day - 1:02d}', 'Internal test - template v2', 6, 83.3, 50.0, 'Sent'])
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['date', 'subject', 'delivered', 'open_pct', 'click_pct', 'status'])
        w.writerows(rows)


# --------------------------------------------------------------------------- months
CONTEXT = {
    '2025-04': 'New application laboratory opened (corporate news).',
    '2025-05': 'European lab medicine congress.', '2025-07': 'Annual clinical lab congress (US). No newsletter sent.',
    '2025-08': 'LinkedIn follower figures were not captured this month.',
    '2025-09': 'CRP webinar announced.', '2025-10': 'CRP webinar.', '2025-11': 'Launch: recombinant HBsAg antigen AG3307.',
    '2026-01': 'Influenza and respiratory panel brochure published.', '2026-02': 'HIV-1 p24 application note published.',
    '2026-03': 'Launch: recombinant GFAP antigen AG3215.', '2026-05': 'European lab medicine congress.',
}


def month_snapshot(mid, i, followers, export_path):
    interest = {a: area_interest(a, i, mid) for a in CATALOGUE}
    nl = NL.summarise(export_path, *S.bounds(mid))
    web, ai = website_block(mid, i, nl['all_sends']['sends'] > 0)
    snap = {
        'linkedin': linkedin_block(mid, i, followers),
        'website': web,
        'leadfeeder': leadfeeder_block(mid, i, interest),
        'newsletter': nl,
        'search': search_block(mid, i, interest),
        'awareness': awareness_block(ai, web, interest),
        'context': {'notes': CONTEXT.get(mid, ''), 'source': 'synthetic'},
        'gaps': [],
    }
    if snap['linkedin']['followers_gained'] is None:
        snap['gaps'].append('LinkedIn followers not captured. LinkedIn only shows a rolling window, so this month cannot be recovered.')
    if snap['search']['partial']:
        snap['gaps'].append('Search Console has %d of %d days (provider-side gap). Compare per day, not totals.'
                            % (snap['search']['days_covered'], snap['search']['days_in_period']))
    if mid in ('2025-11', '2025-12'):
        snap['gaps'].append('About 2,000 Direct sessions at ~5%% engagement are suspected bot traffic; sessions are inflated, '
                            'so Direct traffic is not used as a brand metric.')
    if mid >= '2026-05':
        snap['gaps'].append('Product-page impressions jumped from patient searches (TSH, D-dimer) that almost never click. '
                            'Read clicks and position, not impressions.')
    return snap


# --------------------------------------------------------------------------- quarters
def union(vals, overlap=.55):
    """Simulated re-pull of a distinct count over a quarter: never the sum of the months."""
    vals = [v for v in vals if v]
    if not vals:
        return 0
    return round(max(vals) + (1 - overlap) * (sum(vals) - max(vals)))


def merge_rows(lists, key, fields, distinct=()):
    out = {}
    for rows in lists:
        for r in rows:
            b = out.setdefault(r[key], {k: v for k, v in r.items() if k not in fields and k not in distinct})
            for f in fields:
                b[f] = b.get(f, 0) + (r.get(f) or 0)
            for f in distinct:
                b.setdefault('_' + f, []).append(r.get(f) or 0)
    for b in out.values():
        for f in distinct:
            b[f] = union(b.pop('_' + f))
    return list(out.values())


def quarter_snapshot(qid, months):
    agg, _ = S.aggregate(months, qid)
    lf = [m['leadfeeder'] for m in months]
    agg['leadfeeder'] = {
        'source': 'synthetic re-pull over the whole quarter (distinct counts are never summed)',
        'visits': sum(x['visits'] for x in lf),
        'download_events': sum(x['download_events'] for x in lf),
        **{k: union([x[k] for x in lf]) for k in ('companies', 'companies_downloading', 'companies_contact', 'companies_form')},
        **{k + '_sum_if_double_counted': sum(x[k] for x in lf) for k in ('companies', 'companies_downloading')},
        'monthly': [{'month': m['period'], 'companies': m['leadfeeder']['companies']} for m in months],
        'sections': sorted(merge_rows([x['sections'] for x in lf], 'section', (), ('companies',)), key=lambda r: -r['companies']),
        'top_product_pages': sorted(merge_rows([x['top_product_pages'] for x in lf], 'page', (), ('companies',)), key=lambda r: -r['companies']),
        'top_category_pages': sorted(merge_rows([x['top_category_pages'] for x in lf], 'page', (), ('companies',)), key=lambda r: -r['companies']),
        'top_news_pages': sorted(merge_rows([x['top_news_pages'] for x in lf], 'page', (), ('companies',)), key=lambda r: -r['companies']),
        'top_downloads': sorted(merge_rows([x['top_downloads'] for x in lf], 'file', ('downloads',), ('companies',)), key=lambda r: -r['downloads']),
        'downloads_by_area': sorted(merge_rows([x['downloads_by_area'] for x in lf], 'area', (), ('companies',)), key=lambda r: -r['companies']),
    }
    # search: sum counts, re-derive rates and impression-weighted position
    sr = [m['search'] for m in months]
    def wpos(rows):
        im = sum(r['impressions'] for r in rows)
        return round(sum(r['position'] * r['impressions'] for r in rows) / im, 1) if im else None
    pp = [x['product_pages'] for x in sr]
    pc, pi = sum(x['clicks'] for x in pp), sum(x['impressions'] for x in pp)
    groups = merge_rows([x['by_group'] for x in sr], 'group', ('clicks', 'impressions'))
    for g in groups:
        rows = [r for x in sr for r in x['by_group'] if r['group'] == g['group']]
        g['position'] = wpos(rows)
        g['ctr'] = round(g['clicks'] / g['impressions'] * 100, 2)
    bclk = sum(x['brand']['clicks'] for x in sr)
    qclk = sum(x['brand']['query_clicks'] for x in sr)
    tc, ti = sum(x['clicks'] for x in sr), sum(x['impressions'] for x in sr)
    agg['search'] = {
        'source': sr[0]['source'],
        'days_covered': sum(x['days_covered'] for x in sr), 'days_in_period': sum(x['days_in_period'] for x in sr),
        'clicks': tc, 'impressions': ti, 'ctr': round(tc / ti * 100, 2), 'position': wpos(sr),
        'product_pages': {'clicks': pc, 'impressions': pi, 'ctr': round(pc / pi * 100, 2), 'position': wpos(pp),
                          'pages_appearing': union([x['pages_appearing'] for x in pp], .85),
                          'pages_clicked': union([x['pages_clicked'] for x in pp], .7)},
        'all_by_host': merge_rows([x['all_by_host'] for x in sr], 'host', ('clicks', 'impressions'), ('pages',)),
        'by_group': sorted(groups, key=lambda g: -g['clicks']),
        'top_product_pages': sorted(merge_rows([x['top_product_pages'] for x in sr], 'page', ('clicks', 'impressions')),
                                    key=lambda r: -r['clicks'])[:25],
        'brand': {'clicks': bclk, 'impressions': sum(x['brand']['impressions'] for x in sr), 'query_clicks': qclk,
                  'top_queries': sorted(merge_rows([x['brand']['top_queries'] for x in sr], 'query', ('clicks', 'impressions')),
                                        key=lambda r: -r['clicks']),
                  'share_of_query_clicks': round(bclk / qclk * 100, 1)},
    }
    for r in agg['search']['top_product_pages']:
        r['position'] = wpos([p for x in sr for p in x['top_product_pages'] if p['page'] == r['page']])
    agg['search']['partial'] = agg['search']['days_covered'] < agg['search']['days_in_period']
    aw = [m['awareness'] for m in months]
    ai = sum(x['ai_sessions'] for x in aw)
    agg['awareness'] = {
        'ai_sessions': ai, 'ai_engaged_sessions': sum(x['ai_engaged_sessions'] for x in aw),
        'ai_by_source': sorted(merge_rows([x['ai_by_source'] for x in aw], 'source', ('sessions', 'engaged')), key=lambda r: -r['sessions']),
        'product_page_views': sum(x['product_page_views'] for x in aw),
        'product_views_by_group': sorted(merge_rows([x['product_views_by_group'] for x in aw], 'group', ('views',)), key=lambda r: -r['views']),
    }
    agg['context'] = {'notes': ' '.join(m['context']['notes'] for m in months if m['context']['notes']), 'source': 'synthetic'}
    agg.pop('needs_repull', None)
    agg.pop('built_from', None)
    return agg


def write(out_dir, pid, payload):
    start, end = S.bounds(pid)
    payload.update({'schema_version': S.SCHEMA_VERSION, 'period': pid, 'start': start, 'end': end,
                    'captured_at': end + 'T23:59:00+00:00', 'synthetic': True})
    with open(os.path.join(out_dir, pid + '.json'), 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=1, ensure_ascii=False)


def main(out_dir):
    os.makedirs(os.path.join(out_dir, 'raw'), exist_ok=True)
    for p in os.listdir(out_dir):
        if p.endswith('.json'):
            os.remove(os.path.join(out_dir, p))
    export = os.path.join(out_dir, 'raw', 'newsletter_export.csv')
    write_newsletter_export(export)
    followers = {'total': 1850}
    snaps = {}
    for i, mid in enumerate(MONTHS):
        snaps[mid] = month_snapshot(mid, i, followers, export)
        write(out_dir, mid, snaps[mid])
        snaps[mid]['period'] = mid
    for q in QUARTERS:
        write(out_dir, q, quarter_snapshot(q, [snaps[m] for m in S.months_in(q)]))
    print('wrote %d months + %d quarters to %s' % (len(MONTHS), len(QUARTERS), out_dir))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'data', 'sample'))
