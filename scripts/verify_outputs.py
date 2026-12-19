# -*- coding: utf-8 -*-
"""Independent check of the ten+ products (does not import the planner).

Usage: python3 scripts/verify_outputs.py --case /input/case.json --out /app/output
Exit 0 when every check passes; problems are printed one per line.
"""
import argparse
import json
import os
import re
import sys
import zipfile

REQUIRED = ('result.json', 'deck.json', 'slides.md', 'speaker_notes.md', 'evidence_map.md',
            'evidence_map.json', 'qa_prep.md', 'template_check.md', 'render_log.json',
            'changes.md', 'summary.md', 'run-log.json')
NUM_RE = re.compile(r'\d+(?:\.\d+)?')


def read_text(p):
    with open(p, 'rb') as fh:
        raw = fh.read()
    for enc in ('utf-8-sig', 'utf-8', 'gb18030', 'latin-1'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', 'replace')


def norm(t):
    return re.sub(r'\s+', '', (t or ''))


def strip_ellipsis(t):
    return (t or '').rstrip('…')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--case', default='/input/case.json')
    ap.add_argument('--out', default='/app/output')
    args = ap.parse_args(argv)
    out = args.out
    problems = []

    def seek_source_texts(case_path):
        base = os.path.dirname(os.path.abspath(case_path))
        texts = {}
        mdir = os.path.join(base, 'materials')
        if os.path.isdir(mdir):
            for root, dirs, files in os.walk(mdir):
                dirs.sort()
                for f in sorted(files):
                    if f.lower().endswith(('.md', '.txt', '.json', '.csv', '.tsv', '.tex', '.yml', '.yaml')):
                        p = os.path.join(root, f)
                        rel = os.path.relpath(p, base).replace('\\', '/')
                        try:
                            texts[rel] = read_text(p)
                        except Exception:
                            pass
        try:
            data = json.loads(read_text(case_path))
            if isinstance(data, dict):
                for k, v in data.items():
                    if isinstance(v, str) and len(v) > 200:
                        texts['case.json'] = texts.get('case.json', '') + '\n' + v
        except Exception:
            pass
        return texts

    src_texts = {}
    try:
        case_id = json.loads(read_text(args.case))
    except Exception:
        case_id = None
    if os.path.isfile(args.case):
        src_texts = seek_source_texts(args.case)

    # 1. required files
    for f in REQUIRED:
        if not os.path.isfile(os.path.join(out, f)):
            problems.append('missing product: %s' % f)
    rp = os.path.join(out, 'result.json')
    if not os.path.isfile(rp):
        print('\n'.join(problems) or 'no problems')
        print('problems: %d' % len(problems))
        return 1
    try:
        res = json.loads(read_text(rp))
    except Exception as exc:
        print('result.json invalid: %s' % exc)
        print('problems: 1')
        return 1

    for key in ('case_id', 'status', 'slides', 'evidence', 'qa', 'outputs', 'counts'):
        if key not in res:
            problems.append('result.json missing field: %s' % key)

    # 2. counts
    cnt = res.get('counts') or {}
    if cnt.get('slides') != len(res.get('slides') or []):
        problems.append('counts.slides != len(slides)')
    if cnt.get('evidence') != len(res.get('evidence') or []):
        problems.append('counts.evidence != len(evidence)')
    if cnt.get('qa') != len(res.get('qa') or []):
        problems.append('counts.qa != len(qa)')
    if cnt.get('backup_slides') != len(res.get('backup_slides') or []):
        problems.append('counts.backup_slides mismatch')
    total_sec = sum(int(s.get('seconds') or 0) for s in res.get('slides') or [])
    if total_sec > int(res.get('duration_minutes') or 0) * 60:
        problems.append('timing exceeds duration: %d > %d' % (total_sec, int(res.get('duration_minutes') or 0) * 60))
    if cnt.get('total_seconds') is not None and cnt.get('total_seconds') != total_sec:
        problems.append('counts.total_seconds mismatch')

    # 3. evidence quotes exist verbatim at the cited line
    # gather all text by basename and by relative path
    by_name = {}
    for rel, text in src_texts.items():
        by_name[rel] = text
        by_name.setdefault(os.path.basename(rel), text)
    ev_map = {}
    for e in res.get('evidence') or []:
        ev_map[e.get('id')] = e
        f = e.get('file', '')
        txt = by_name.get(f) or by_name.get(os.path.basename(f))
        if txt is None:
            problems.append('evidence %s cites unknown file %s' % (e.get('id'), f))
            continue
        if norm(e.get('quote', '')) not in norm(txt):
            problems.append('evidence %s quote not found in %s' % (e.get('id'), f))
            continue
        line = e.get('line')
        if isinstance(line, int) and line > 0:
            lines = txt.replace('\r\n', '\n').split('\n')
            if line <= len(lines):
                if norm(e['quote']) not in norm(lines[line - 1]):
                    # allow sentence spanning wrapped lines within +/- 1
                    near = norm(''.join(lines[max(0, line - 2):line + 1]))
                    if norm(e['quote']) not in near:
                        problems.append('evidence %s quote not on cited line %d' % (e.get('id'), line))
            else:
                problems.append('evidence %s line out of range' % e.get('id'))
        else:
            problems.append('evidence %s has no line locator' % e.get('id'))

    # 4. slide claims / bullets are substrings of their evidence quotes
    for s in res.get('slides') or []:
        sid = s.get('id')
        evs = [ev_map.get(x) for x in (s.get('evidence') or []) if ev_map.get(x)]
        quotes = [e.get('quote', '') for e in evs]
        joined = norm(' '.join(quotes))
        for field in ('claim', 'title'):
            val = strip_ellipsis(s.get(field) or '')
            if field == 'title' and s.get('role') in ('title',):
                continue
            if val and field == 'claim' and norm(val) and norm(val) not in joined:
                # claim may be a leading clause of a quote
                if not any(norm(val) in norm(q) for q in quotes):
                    problems.append('%s claim not grounded in its evidence: %s' % (sid, val[:30]))
        if s.get('claim'):
            nums = set(NUM_RE.findall(s['claim']))
            for n in nums:
                if n not in joined:
                    problems.append('%s claim number %s not in evidence' % (sid, n))
        for b in s.get('bullets') or []:
            val = strip_ellipsis(b)
            if norm(val) and not any(norm(val) in norm(q) for q in quotes):
                problems.append('%s bullet not grounded in its evidence: %s' % (sid, val[:30]))
            for n in NUM_RE.findall(b):
                if n not in joined:
                    problems.append('%s bullet number %s not in evidence' % (sid, n))
        for x in s.get('evidence') or []:
            if x not in ev_map:
                problems.append('%s references unknown evidence %s' % (sid, x))

    # 5. QA evidence ids exist
    for q in res.get('qa') or []:
        for x in q.get('evidence') or []:
            if x not in ev_map:
                problems.append('%s references unknown evidence %s' % (q.get('id'), x))

    # 6. deck.json agrees with result.json
    try:
        deck = json.loads(read_text(os.path.join(out, 'deck.json')))
        if len(deck.get('slides') or []) != len(res.get('slides') or []):
            problems.append('deck.json slide count differs from result.json')
        if [s.get('id') for s in deck.get('slides') or []] != [s.get('id') for s in res.get('slides') or []]:
            problems.append('deck.json slide ids differ')
    except Exception as exc:
        problems.append('deck.json unreadable: %s' % type(exc).__name__)

    # 7. outputs listed exist
    for k, v in (res.get('outputs') or {}).items():
        if v is None:
            continue
        if not os.path.isfile(os.path.join(out, v)):
            problems.append('listed output missing: %s' % v)

    # 8. pptx integrity
    pptx = os.path.join(out, 'deck.pptx')
    if os.path.isfile(pptx):
        try:
            with zipfile.ZipFile(pptx) as z:
                names = z.namelist()
                if '[Content_Types].xml' not in names or 'ppt/presentation.xml' not in names:
                    problems.append('deck.pptx missing core parts')
                n_slides = len([n for n in names if re.match(r'ppt/slides/slide\d+\.xml$', n)])
                if n_slides != len([s for s in res.get('slides') or [] if s.get('role') != 'title'] or []) + 1 and n_slides != len(res.get('slides') or []):
                    # expected = all non-backup slides
                    expected = len([s for s in res.get('slides') or [] if not s.get('backup')])
                    if n_slides != expected:
                        problems.append('deck.pptx slide count %d != %d' % (n_slides, expected))
                for n in names:
                    if n.endswith('.xml') or n.endswith('.rels'):
                        import xml.etree.ElementTree as ET
                        try:
                            ET.fromstring(z.read(n))
                        except Exception as exc:
                            problems.append('deck.pptx invalid xml %s: %s' % (n, type(exc).__name__))
        except zipfile.BadZipFile:
            problems.append('deck.pptx is not a valid zip')
    elif res.get('outputs', {}).get('deck_pptx'):
        problems.append('result lists deck_pptx but file is missing')

    # 9. markdown files non-empty
    for f in ('slides.md', 'speaker_notes.md', 'evidence_map.md', 'qa_prep.md',
              'template_check.md', 'changes.md', 'summary.md'):
        p = os.path.join(out, f)
        if os.path.isfile(p) and len(read_text(p).strip()) < 20:
            problems.append('%s is nearly empty' % f)

    for p in problems:
        print(p)
    print('problems: %d' % len(problems))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
