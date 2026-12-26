"""Refresh the GitHub profile cards with Python 3.10+ (no dependencies)."""
import json
import os
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

USER = 'ramdadev'
OUT = Path(__file__).parent / 'assets' / 'cards'
TODAY = datetime.now(timezone.utc).date()
INK, PAPER, LIME, PURPLE, PINK, ORANGE = '#121212', '#F4F1EA', '#CDF564', '#4100F5', '#F573A0', '#FF6B3D'
COLORS = [LIME, PINK, ORANGE, '#2DD4BF', PAPER, '#C9B8FF']


def api(path):
    headers = {}
    if token := os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = f'Bearer {token}'
    with urlopen(Request(f'https://api.github.com/users/{USER}{path}', headers=headers), timeout=25) as response:
        return json.load(response)


def calendar(year):
    url = f'https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31'
    with urlopen(url, timeout=25) as response:
        page = response.read().decode()
    # The level is a color bucket; exact daily counts are in the adjacent tooltip.
    entries = re.findall(r'data-date="([0-9-]+)"[^>]*></td>\s*<tool-tip[^>]*>(No|[0-9,]+) contributions? on', page)
    days = {date.fromisoformat(day): int(n.replace(',', '')) if n != 'No' else 0 for day, n in entries}
    start = date(year, 1, 1)
    end = min(TODAY, date(year, 12, 31))
    return {start + timedelta(days=i): days[start + timedelta(days=i)] for i in range((end - start).days + 1)}


def text(x, y, value, size=18, color=INK, anchor='start', mono=False):
    font = 'monospace' if mono else 'Arial,sans-serif'
    spacing = 1 if mono else -size * .045 if size >= 32 else 0
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-weight="bold" font-size="{size}" '
            f'letter-spacing="{spacing}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')


def rect(x, y, w, h, color, radius=5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>'


def card(name, title, w, h, bg, items):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<title>{escape(title)}</title>', rect(6, 6, w-12, h-12, bg, 28), *items, '</svg>']
    (OUT / f'{name}.svg').write_text('\n'.join(parts) + '\n', encoding='utf-8')


def overview(profile, repos, years, recent):
    total = sum(years.values())
    items = [text(36, 52, f'GITHUB · SINCE {min(years)}', 14, LIME, mono=True),
             text(30, 151, f'{total:,}', 90, LIME), text(36, 189, 'contributions, all time', 25, PAPER),
             text(36, 221, f'+{sum(recent.values()):,} in the last 365 days', 17, PAPER)]
    metrics = [('PUBLIC REPOS', profile['public_repos']), ('STARS EARNED', sum(r['stargazers_count'] for r in repos)),
               ('FOLLOWERS', profile['followers']), ('FOLLOWING', profile['following'])]
    for i, (label, value) in enumerate(metrics):
        x, y = 36 + i % 2 * 195, 260 + i // 2 * 102
        items.extend([rect(x, y, 178, 1, '#8966FF'), text(x, y+31, label, 13, PAPER, mono=True), text(x, y+77, value, 40, PAPER)])
    card('stats', f'{total:,} GitHub contributions', 450, 480, PURPLE, items)

    streak = best = 0
    for count in recent.values():
        streak = streak + 1 if count else 0
        best = max(best, streak)
    active = sum(n > 0 for n in recent.values())
    items = [text(36, 52, 'LONGEST STREAK · LAST 365 DAYS', 14, mono=True),
             text(30, 151, best, 90), text(36, 194, 'days in a row.', 36),
             text(411, 132, f'{active/365:.0%}', 38, anchor='end'), text(411, 157, 'DAYS ACTIVE', 13, anchor='end', mono=True),
             rect(36, 230, 378, 1, '#98B84A'), text(36, 278, f'Active on {active} of 365 days', 23)]
    counts = [sum(n > 0 for d, n in recent.items() if d.weekday() == i) for i in range(7)]
    for i, (day, count) in enumerate(zip('Mon Tue Wed Thu Fri Sat Sun'.split(), counts)):
        x = 37 + 55*i
        height = round(97*count/max(1, max(counts)))
        items.extend([rect(x, 412-height, 43, height, INK, 8), text(x+21, 402-height, count, 14, anchor='middle'),
                      text(x+21, 440, day, 14, anchor='middle')])
    card('activity', f'Longest streak: {best} days. Active days by weekday.', 450, 480, LIME, items)


def languages(repos):
    counts = Counter(r['language'] for r in repos if r['language'])
    ranking = counts.most_common()
    if len(ranking) > 6:
        ranking = ranking[:5] + [('Other', sum(n for _, n in ranking[5:]))]
    number = ranking[0][1]
    leaders = [language for language, n in counts.items() if n == number]
    top = ' · '.join(leaders)
    if len(top) > 29:
        top = f'{len(leaders)} languages tied'
    share = f'{number/counts.total():.0%}' + (' each' if len(leaders) > 1 else '')
    items = [text(38, 49, 'PRIMARY LANGUAGES · PUBLIC NON-FORK REPOS WITH A LANGUAGE', 14, PAPER, mono=True),
             text(34, 121, top, min(62, 1050 // len(top)), LIME), text(862, 121, share, 36, LIME, 'end')]
    x = 38
    for i, (label, count) in enumerate(ranking):
        width = round(824*count/counts.total())
        items.append(rect(x, 148, width-4, 24, COLORS[i], 8))
        x += width
        left, y = 38 + 282*(i%3), 211 + 34*(i//3)
        items.extend([rect(left, y-13, 14, 14, COLORS[i]), text(left+24, y, label, 17, PAPER),
                      text(left+251, y, f'{count/counts.total():.0%}', 17, COLORS[i], 'end')])
    card('languages', 'Primary languages by repository count', 900, 282, '#5825DF', items)


def history(years, recent):
    monthly = Counter(d.strftime('%Y-%m') for d, n in recent.items() if n)
    totals = Counter()
    for d, n in recent.items():
        totals[d.strftime('%Y-%m')] += n
    peak = max(totals, key=totals.get)
    items = [text(36, 51, 'BUSIEST MONTH · LAST 365 DAYS', 14, mono=True),
             text(32, 126, datetime.strptime(peak, '%Y-%m').strftime('%b %Y'), 58),
             text(36, 164, f'{totals[peak]:,} contributions · {monthly[peak]} active days', 19)]
    for i, (month, count) in enumerate(totals.items()):
        height = round(121*count/max(1, totals[peak]))
        items.append(rect(36+30*i, 321-height, 22, height, PAPER if month == peak else INK))
    items.extend([text(36, 350, min(recent).strftime('%b %Y'), 15), text(414, 350, TODAY.strftime('%b %Y'), 15, anchor='end')])
    card('monthly', 'Monthly contributions over the last 365 days', 450, 388, ORANGE, items)

    peak = max(years, key=years.get)
    items = [text(36, 51, 'CONTRIBUTIONS PER YEAR', 14, mono=True), text(32, 126, peak, 64, PURPLE),
             text(36, 164, f'Best year · {years[peak]:,} contributions', 19)]
    width = 380 // len(years)
    for i, (year, count) in enumerate(years.items()):
        x = 36 + width*i
        height = max(3, round(105*count/max(1, years[peak])))
        items.extend([rect(x, 321-height, width-10, height, PURPLE if year == peak else INK, 10),
                      text(x+width//2-5, 309-height, f'{count:,}', 16, anchor='middle'),
                      text(x+width//2-5, 350, year, 16, anchor='middle')])
    card('history', 'Yearly GitHub contributions', 450, 388, PINK, items)


def daily_activity(recent):
    dates = [TODAY - timedelta(days=i) for i in range(30, -1, -1)]
    counts = [recent[day] for day in dates]
    peak = max(counts)
    ceiling = max(2, 2 * ((peak + 1) // 2))
    items = [text(38, 50, 'MORE GITHUB STATS · LAST 31 DAYS', 15, LIME, mono=True),
             text(36, 105, f'{sum(counts):,} contributions', 42, PAPER),
             text(862, 98, f'{sum(n > 0 for n in counts)} active days', 19, PAPER, 'end')]
    for y, value in [(147, ceiling), (211, ceiling // 2), (275, 0)]:
        items.extend([rect(78, y, 780, 1, '#393939'), text(63, y+5, value, 14, '#C9C6BF', 'end')])
    points = [(78 + 26*i, 275 - round(128*n/ceiling)) for i, n in enumerate(counts)]
    line = ' '.join(f'{x},{y}' for x, y in points)
    items.extend([f'<polygon points="78,275 {line} 858,275" fill="{LIME}" opacity=".12"/>',
                  f'<polyline points="{line}" fill="none" stroke="{LIME}" stroke-width="3" stroke-linejoin="round"/>'])
    for i, (x, y) in enumerate(points):
        color = PINK if peak and counts[i] == peak else LIME
        items.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        if i % 5 == 0:
            items.append(text(x, 308, dates[i].strftime('%d %b'), 14, '#C9C6BF', 'middle'))
    card('daily', 'Daily GitHub contributions over the last 31 days', 900, 344, INK, items)


def projects():
    selected = [
        ('she-app', 'SHE App', 'Smart Home Environment', 'built with Flutter.', 'Dart'),
        ('sistem-pakar-ispa', 'Sistem Pakar ISPA', 'An expert system using fuzzy', 'logic and forward chaining.', 'Python'),
        ('notulensi-rapat-web-app', 'Notulensi Rapat', 'A Laravel web app for', 'recording meeting minutes.', 'PHP'),
    ]
    for i, (slug, name, line1, line2, lang) in enumerate(selected):
        accent = COLORS[i]
        items = [rect(29, 29, 52, 52, accent, 15), text(55, 64, name[0], 26, anchor='middle'),
                 text(266, 61, '↗', 26, PAPER, 'end'), text(29, 119, name, 23, PAPER),
                 text(29, 151, line1, 16, '#C9C6BF'), text(29, 174, line2, 16, '#C9C6BF'),
                 rect(29, 210, 12, 12, accent, 6), text(50, 222, lang, 15, PAPER)]
        card(slug, name, 300, 252, '#161616', items)


def main():
    profile = api('')
    repos = []
    page = 1
    while True:
        batch = api(f'/repos?per_page=100&page={page}')
        repos.extend(r for r in batch if not r['fork'] and not r['private'])
        if len(batch) < 100:
            break
        page += 1
    start = int(profile['created_at'][:4])
    days = {}
    years = {}
    for year in range(start, TODAY.year + 1):
        values = calendar(year)
        years[year] = sum(values.values())
        days.update(values)
    recent = {d: n for d, n in days.items() if (TODAY-d).days < 365}
    OUT.mkdir(parents=True, exist_ok=True)
    overview(profile, repos, years, recent)
    languages(repos)
    history(years, recent)
    daily_activity(recent)
    projects()


if __name__ == '__main__':
    main()
