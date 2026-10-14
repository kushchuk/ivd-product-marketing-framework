"""Turn an email-platform send export into newsletter figures, with resend detection.

Most email platforms export one row per SEND. A common B2B practice is to send a
newsletter once, then re-send it to everyone who did not open it. Counted naively,
that doubles the apparent number of newsletters and drags the open rate down, which
makes diligent follow-up look like decline.

This module:
  1. drops internal tests (specific phrases only - see INTERNAL_MARKERS)
  2. collapses same-day batch splits of one send into a single send
  3. flags a send as a RESEND when its recipient count matches the previous send's
     non-openers within RESEND_TOLERANCE - arithmetic, not subject-line guessing
  4. reports rates two ways: all sends (headline) and initial sends only (like-for-like)

Rates are always volume-weighted from delivered counts, never averaged.

Input CSV columns (header names, any order): date (YYYY-MM-DD), subject, delivered,
open_pct, click_pct, status. Odoo, Mailchimp, HubSpot etc. exports map onto these.

Usage:
    python detect_resends.py <export.csv> <start YYYY-MM-DD> <end YYYY-MM-DD>
"""
import sys
import csv
import json
import datetime

RESEND_TOLERANCE = 0.10   # recipients within 10% of the prior send's non-openers => resend

# Specific phrases only. Matching a bare word like "test" also drops real campaigns
# whose subject happens to contain it ("Testosterone assay update").
INTERNAL_MARKERS = ['test newsletter', 'internal test', 'testing newsletter', 'template v2', 'test v2']


def is_internal(subject):
    s = (subject or '').lower()
    return any(m in s for m in INTERNAL_MARKERS)


def load_sends(path):
    out = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if (r.get('status') or 'Sent') != 'Sent' or not r.get('delivered'):
                continue
            if is_internal(r.get('subject')):
                continue
            out.append({
                'date': datetime.date.fromisoformat(r['date']),
                'subject': r['subject'],
                'delivered': int(r['delivered']),
                'open_pct': float(r['open_pct'] or 0),
                'click_pct': float(r['click_pct'] or 0),
            })
    out.sort(key=lambda x: x['date'])
    return out


def mark_resends(sends):
    """Collapse batch splits, then flag each send as 'Initial' or 'Resend'."""
    collapsed = []
    for s in sends:
        if collapsed:
            prev = collapsed[-1]
            if prev['date'] == s['date'] and prev['subject'] == s['subject']:
                tot = prev['delivered'] + s['delivered']
                prev['open_pct'] = (prev['open_pct'] * prev['delivered'] + s['open_pct'] * s['delivered']) / tot
                prev['click_pct'] = (prev['click_pct'] * prev['delivered'] + s['click_pct'] * s['delivered']) / tot
                prev['delivered'] = tot
                prev['batches'] += 1
                continue
        collapsed.append(dict(s, batches=1))

    for i, s in enumerate(collapsed):
        s['type'] = 'Initial'
        if i == 0:
            continue
        prev = collapsed[i - 1]
        non_openers = prev['delivered'] * (1 - prev['open_pct'] / 100)
        if non_openers > 0 and abs(s['delivered'] - non_openers) / non_openers <= RESEND_TOLERANCE:
            s['type'] = 'Resend'
            s['follows'] = prev['subject']
    return collapsed


def weighted(sends):
    d = sum(s['delivered'] for s in sends)
    if not d:
        return {'sends': 0, 'delivered': 0, 'open': None, 'click': None}
    return {
        'sends': len(sends),
        'delivered': d,
        'open': round(sum(s['delivered'] * s['open_pct'] for s in sends) / d, 1),
        'click': round(sum(s['delivered'] * s['click_pct'] for s in sends) / d, 1),
    }


def summarise(path, start, end):
    """Newsletter block for one period. Sends belong to the period of their send date."""
    start, end = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end)
    all_sends = mark_resends(load_sends(path))      # detect across the WHOLE export first
    period = [s for s in all_sends if start <= s['date'] <= end]
    initial = [s for s in period if s['type'] == 'Initial']
    resend = [s for s in period if s['type'] == 'Resend']
    return {
        'newsletters': len(initial),
        'all_sends': weighted(period),
        'initial_sends': weighted(initial),
        'resends': weighted(resend),
        'sends': [{
            'date': s['date'].isoformat(),
            'subject': s['subject'],
            'type': s['type'],
            'delivered': s['delivered'],
            'open': round(s['open_pct'], 1),
            'click': round(s['click_pct'], 1),
            'batches': s['batches'],
            'follows': s.get('follows'),
        } for s in period],
    }


if __name__ == '__main__':
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    print(json.dumps(summarise(*sys.argv[1:4]), indent=2, ensure_ascii=False))
