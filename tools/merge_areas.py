#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge near-duplicate Madinah neighbourhood pages into district pages + one hub.

20 neighbourhoods -> 4 district pages (existing URLs kept) + areas.html hub (12).
Writes the merged pages, leaves the sources in place (deletion is a separate step).
"""
import re, os, json, urllib.parse, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GROUPS = [
    dict(anchor='madinah-quba', absorb='madinah-shafiyah',
         ar_old='حي قباء بالمدينة المنورة', ar_new='قباء والشفية وجنوب المدينة المنورة',
         en_old='Quba, Madinah', en_new='Quba & Al-Shafiyah, South Madinah',
         ar_a='قباء', ar_b='الشفية', en_a='Quba', en_b='Al-Shafiyah',
         ar_sa=('حي قباء بالمدينة المنورة', 'حي الشفية بالمدينة المنورة'),
         en_sa=('Quba, Madinah', 'Al-Shafiyah, Madinah')),
    dict(anchor='madinah-uhud', absorb='madinah-uyun',
         ar_old='حي أحد بالمدينة المنورة', ar_new='أحد والعيون وشمال المدينة المنورة',
         en_old='Uhud, Madinah', en_new='Uhud & Al-Uyun, North Madinah',
         ar_a='أحد', ar_b='العيون', en_a='Uhud', en_b='Al-Uyun',
         ar_sa=('حي أحد بالمدينة المنورة', 'حي العيون بالمدينة المنورة'),
         en_sa=('Uhud, Madinah', 'Al-Uyun, Madinah')),
    dict(anchor='madinah-hamraa', absorb='madinah-aridh',
         ar_old='حي الحمراء بالمدينة', ar_new='الحمراء والعريض وشرق المدينة',
         en_old='Al-Hamraa, Madinah', en_new='Al-Hamraa & Al-Aridh, East Madinah',
         ar_a='الحمراء', ar_b='العريض', en_a='Al-Hamraa', en_b='Al-Aridh',
         ar_sa=('حي الحمراء بالمدينة المنورة', 'حي العريض بالمدينة المنورة'),
         en_sa=('Al-Hamraa, Madinah', 'Al-Aridh, Madinah')),
    dict(anchor='madinah-aziziyah', absorb='madinah-urwah',
         ar_old='حي العزيزية بالمدينة', ar_new='العزيزية وعروة وغرب المدينة',
         en_old='Al-Aziziyah, Madinah', en_new='Al-Aziziyah & Urwah, West Madinah',
         ar_a='العزيزية', ar_b='عروة', en_a='Al-Aziziyah', en_b='Urwah',
         ar_sa=('حي العزيزية بالمدينة المنورة', 'حي عروة بالمدينة المنورة'),
         en_sa=('Al-Aziziyah, Madinah', 'Urwah, Madinah')),
]

HUB = [
    ('madinah-bani-muawiyah', 'بني معاوية', 'Bani Muawiyah'),
    ('madinah-difa', 'الدفاع', 'Al-Difa'),
    ('madinah-faysaliyah', 'الفيصلية', 'Al-Faysaliyah'),
    ('madinah-iskan', 'الإسكان', 'Al-Iskan'),
    ('madinah-khalidiyah', 'الخالدية', 'Al-Khalidiyah'),
    ('madinah-masani', 'المصانع', 'Al-Masani'),
    ('madinah-nakheel', 'النخيل', 'Al-Nakheel'),
    ('madinah-nuzhah', 'النزهة', 'Al-Nuzhah'),
    ('madinah-rawabi', 'الروابي', 'Al-Rawabi'),
    ('madinah-salam', 'السلام', 'Al-Salam'),
    ('madinah-salamah', 'السلامة', 'Al-Salamah'),
    ('madinah-taybah', 'طيبة', 'Taybah'),
]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def write(rel, s):
    p = os.path.join(ROOT, rel)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def local_parts(html):
    """Return (heading, paragraphs, faqs, figure) of the local section."""
    i = html.find('<section class="section local">')
    j = html.find('</section>', i)
    seg = html[i:j]
    head = re.search(r'<h2[^>]*>(.*?)</h2>', seg, re.S)
    faqs = re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', seg, re.S)
    fig = re.search(r'<figure.*?</figure>', seg, re.S)
    body = re.sub(r'<details>.*?</details>', '', seg, flags=re.S)
    body = re.sub(r'<figure.*?</figure>', '', body, flags=re.S)
    body = re.sub(r'<h2[^>]*>.*?</h2>', '', body, flags=re.S)
    paras = re.findall(r'<p>(.*?)</p>', body, re.S)
    return (head.group(1) if head else ''), paras, faqs, (fig.group(0) if fig else '')


def build_local(title, blocks, figure=''):
    out = ['<section class="section local"><h2 class="section-title">%s</h2>' % title]
    for name, paras, faqs in blocks:
        out.append('<h3>%s</h3>' % name)
        for p in paras:
            out.append('<p>%s</p>' % p)
        for q, a in faqs:
            out.append('<details><summary>%s</summary><p>%s</p></details>' % (q, a))
    if figure:
        out.append(figure)
    return ''.join(out)


def replace_local(html, new_local):
    i = html.find('<section class="section local">')
    j = html.find('</section>', i) + len('</section>')
    return html[:i] + new_local + html[j:]


def swap(html, old, new):
    return html.replace(old, new)


def main():
    report = []
    # ---- district pages
    for g in GROUPS:
        for lang in ('ar', 'en'):
            rel = ('areas/%s.html' % g['anchor']) if lang == 'ar' else ('en/areas/%s.html' % g['anchor'])
            s = read(rel)
            old = g['ar_old'] if lang == 'ar' else g['en_old']
            new = g['ar_new'] if lang == 'ar' else g['en_new']
            before_len = len(s)
            # metadata + visible text
            s = swap(s, old, new)
            # url-encoded occurrences (whatsapp prefilled text)
            s = swap(s, urllib.parse.quote(old), urllib.parse.quote(new))
            s = swap(s, urllib.parse.quote_plus(old), urllib.parse.quote_plus(new))
            # absorbed page content
            arel = ('areas/%s.html' % g['absorb']) if lang == 'ar' else ('en/areas/%s.html' % g['absorb'])
            a = read(arel)
            ah, ap, af, _afig = local_parts(a)
            bh, bp, bf, bfig = local_parts(s)
            a_name = g['ar_a'] if lang == 'ar' else g['en_a']
            b_name = g['ar_b'] if lang == 'ar' else g['en_b']
            if lang == 'ar':
                ltitle = 'عن أحياء %s و%s وعزل الأسطح' % (a_name, b_name)
                blk_b = ('حي %s' % b_name, ap, af)
                blk_a = ('حي %s' % a_name, bp, bf)
            else:
                ltitle = 'About %s and %s districts and roof insulation' % (a_name, b_name)
                blk_b = ('%s district' % b_name, ap, af)
                blk_a = ('%s district' % a_name, bp, bf)
            s = replace_local(s, build_local(ltitle, [blk_a, blk_b], bfig))
            # schema areaServed: single Place -> list of two
            sa = g['ar_sa'] if lang == 'ar' else g['en_sa']
            s = re.sub(r'"areaServed": \{"@type": "Place", "name": "[^"]*"\}',
                       '"areaServed": [{"@type": "Place", "name": "%s"}, {"@type": "Place", "name": "%s"}]'
                       % (sa[0], sa[1]),
                       s)
            write(rel, s)
            report.append((rel, before_len, len(s), len(re.findall(r'<details>', s))))
    # ---- hub pages
    for lang in ('ar', 'en'):
        rel = 'areas.html' if lang == 'ar' else 'en/areas.html'
        s = read(rel)
        blocks = []
        for slug, ar_name, en_name in HUB:
            arel = ('areas/%s.html' % slug) if lang == 'ar' else ('en/areas/%s.html' % slug)
            h, p, f, _fig = local_parts(read(arel))
            name = ('حي %s' % ar_name) if lang == 'ar' else ('%s district' % en_name)
            blocks.append((slug, name, p, f))
        parts = []
        for slug, name, p, f in blocks:
            parts.append('<h3 id="%s">%s</h3>' % (slug, name))
            for para in p:
                parts.append('<p>%s</p>' % para)
            for q, a in f:
                parts.append('<details><summary>%s</summary><p>%s</p></details>' % (q, a))
        title = 'أحياء المدينة المنورة التي نخدمها' if lang == 'ar' else 'Madinah districts we serve'
        intro = ('<p style="text-align:center;color:#5d6f81">%s</p>' %
                 ('لكل حي طبيعة أسطح مختلفة، وهذه ملاحظاتنا عن كل حي نخدمه في المدينة المنورة.'
                  if lang == 'ar' else
                  'Every district has different roofs; these are our notes on each Madinah district we serve.'))
        section = '<section class="section local"><h2 class="section-title">%s</h2>%s%s</section>' % (title, intro, ''.join(parts))
        # insert before the closing </main>
        k = s.rfind('</main>')
        s = s[:k] + section + s[k:]
        write(rel, s)
        report.append((rel, 0, len(s), len(re.findall(r'<details>', s))))
    for r in report:
        print(r)


if __name__ == '__main__':
    main()
