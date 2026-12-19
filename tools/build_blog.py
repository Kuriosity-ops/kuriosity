"""Builds the Kuriosity blog from the posts in _blog/posts/*.md.

Usage (from anywhere):  python3 tools/build_blog.py

It writes:
  blog/index.html        the blog home  (live at /blog)
  blog/<slug>.html       one page per post (live at /blog/<slug>)
  blog/feed.xml          an RSS feed
  sitemap.xml            every page of the site, blog included
  index.html             the "From the blog" box on the home page (between BLOG markers)

How to add a post: copy any file in _blog/posts/, change the top part (title, date,
description, tag, sources) and the text, then run this script. File name = web address.

Post text is simple Markdown:  ## Heading, ### Small heading, - bullet, 1. numbered,
**bold**, [link text](/seo), > quote. Blank line between paragraphs.

Keyword links: the first time a post mentions a phrase in KEYWORD_LINKS below, it is
linked to the matching Kuriosity page automatically (at most one link per page per post).
"""
import html, json, os, re, sys
from datetime import date

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BASE = 'https://kuriosity-ten.vercel.app'
POSTS_DIR = os.path.join(ROOT, '_blog', 'posts')
LEAF, INK = '#2B7A2B', '#16181D'
SITE_PAGES = ['', 'social-media', 'ads', 'seo', 'blog']

# Phrase (lower case) -> page. Tried in this order: put the best anchor text for each page first.
KEYWORD_LINKS = {
    'digital marketing agency in hyderabad': '/',
    'digital marketing agency': '/',
    'digital marketing': '/',
    'social media marketing agency': '/social-media',
    'social media management': '/social-media',
    'social media marketing': '/social-media',
    'instagram marketing': '/social-media',
    'reels': '/social-media',
    'google ads agency': '/ads',
    'google ads': '/ads',
    'meta ads': '/ads',
    'facebook ads': '/ads',
    'facebook and instagram ads': '/ads',
    'facebook or instagram ads': '/ads',
    'advantage+': '/ads',
    'instagram ads': '/ads',
    'performance max': '/ads',
    'local seo services': '/seo',
    'local seo': '/seo',
    'google business profile': '/seo',
    'seo services': '/seo',
    'search console': '/seo',
    'seo': '/seo',
    'free audit': '/#contact',
    'free mini audit': '/#contact',
    'instagram': '/social-media',
}

idx_path = os.path.join(ROOT, 'index.html')
idx = open(idx_path, encoding='utf-8').read()

def between(s, a, b, inclusive_b=True):
    i = s.index(a); j = s.index(b, i)
    return s[i:j + (len(b) if inclusive_b else 0)]

favicon = re.search(r'<link rel="icon"[^>]*>', idx).group(0)
head_shared = between(idx, '<link rel="stylesheet" href="/assets/chat.css', '</style>')
header = between(idx, '<!-- NAV -->', '</header>')
footer = between(idx, '<!-- FOOTER -->', '</body>', inclusive_b=False)

def nav():
    items = [('/social-media', 'Social media'), ('/ads', 'Ads'), ('/seo', 'SEO'), ('/blog', 'Blog')]
    links = '\n'.join(
        f'<a href="{h}" class="k-navlink" style="text-decoration: none;{" color: " + LEAF + "; font-weight: 600" if h == "/blog" else ""}"'
        f'{" aria-current=\"page\"" if h == "/blog" else ""}>{t}</a>' for h, t in items)
    new = re.sub(r'<a href="#services".*?<a href="#why"[^>]*>Why us</a>(\s*<a href="/blog"[^>]*>Blog</a>)?', links, header, flags=re.S)
    return new.replace('<a href="#top"', '<a href="/"', 1).replace('<a href="#contact" class="nb-btn"', '<a href="/#contact" class="nb-btn"', 1)

# ---------- posts ----------
def parse(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n(.*)', raw, re.S)
    if not m:
        sys.exit(f'{path}: needs a --- top part --- first')
    meta, sources, key = {}, [], None
    for line in m.group(1).splitlines():
        if line.strip().startswith('- ') and key == 'sources':
            sources.append(line.strip()[2:])
        elif ':' in line:
            key, v = line.split(':', 1); key = key.strip(); meta[key] = v.strip().strip('"')
    for need in ('title', 'date', 'description'):
        if not meta.get(need):
            sys.exit(f'{path}: missing "{need}:"')
    meta['date'] = date.fromisoformat(meta['date'])
    meta['slug'] = os.path.splitext(os.path.basename(path))[0]
    meta['sources'] = sources
    meta['body'] = m.group(2).strip()
    meta.setdefault('tag', 'Digital marketing')
    return meta

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    def link(m):
        text, url = m.group(1), m.group(2)
        ext = url.startswith('http') and not url.startswith(BASE)
        return f'<a href="{html.escape(url)}"{" target=\"_blank\" rel=\"noopener\"" if ext else ""} style="color: {LEAF}">{text}</a>'
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, t)

MAX_LINKS_PER_PAGE, MAX_LINKS = 2, 7

# Owner's rule: never link to the Kuriosity site from anything negative. A paragraph, list item or quote
# that contains any of these words gets no automatic links at all.
NEGATIVE = re.compile(r"\b(los[et]|loses|losing|drop\w*|declin\w*|fall\w*|fell|penalt\w*|punish\w*|hurt\w*|harm\w*|damag\w*|"
                      r"risk\w*|warn\w*|ban\w*|block\w*|spam\w*|cut\w*|kill\w*|fail\w*|wrong|mistake\w*|error\w*|"
                      r"crackdown|crack\w* down|suppress\w*|exclud\w*|demot\w*|restrict\w*|limit\w*|problem\w*|bad|worse|worst|"
                      r"scam\w*|fake|fraud\w*|myth\w*|rumou?r\w*|bug\w*|broken|dead|threat\w*|danger\w*|not be|no longer|"
                      r"stop\w*|offender\w*|violat\w*|tired|slow\w*|confus\w*|unclear|nothing to)\b", re.I)

def autolink(body_html):
    """Link the first mention of each keyword to its Kuriosity page (up to 2 links per page, 7 per post).
    Skips text already inside links or headings, and every block that sounds negative (see NEGATIVE)."""
    from collections import Counter
    used = Counter(re.findall(r'href="(/[^"#]*(?:#contact)?)"', body_html))
    total = 0
    blocks = [b for b in re.split(r'(<(?:p|li|blockquote|h2|h3)\b.*?</(?:p|li|blockquote|h2|h3)>)', body_html, flags=re.S) if b]
    linkable = []
    for b in blocks:
        text = re.sub(r'<[^>]+>', ' ', b)
        linkable.append(not NEGATIVE.search(text))
    for phrase, url in KEYWORD_LINKS.items():
        if used[url] >= MAX_LINKS_PER_PAGE or total >= MAX_LINKS:
            continue
        rx = re.compile(r'(?<![\w-])(' + re.escape(phrase) + r')(?![\w-])', re.I)
        done = False
        for bi, b in enumerate(blocks):
            if done or not linkable[bi]:
                continue
            parts = re.split(r'(<a\b.*?</a>|<h[23]\b.*?</h[23]>|<[^>]+>)', b, flags=re.S)
            for i, p in enumerate(parts):
                if not p or p.startswith('<'):
                    continue
                m = rx.search(p)
                if m:
                    a = f'<a href="{url}" style="color: {LEAF}; font-weight: 500">{m.group(1)}</a>'
                    parts[i:i + 1] = [p[:m.start()], a, p[m.end():]]
                    blocks[bi] = ''.join(parts)
                    used[url] += 1; total += 1; done = True
                    break
    return ''.join(blocks)

P = 'font-size: 18px; line-height: 1.75; color: #33363D; margin: 0 0 22px'
H2 = "font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: clamp(26px, 3vw, 34px); line-height: 1.15; letter-spacing: -0.02em; margin: 44px 0 16px"
H3 = "font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: 22px; line-height: 1.25; margin: 32px 0 12px"

def md(body):
    out, block = [], []
    def flush():
        if not block:
            return
        first = block[0]
        if first.startswith('## '):
            out.append(f'<h2 style="{H2}">{inline(first[3:])}</h2>')
        elif first.startswith('### '):
            out.append(f'<h3 style="{H3}">{inline(first[4:])}</h3>')
        elif first.startswith('- '):
            out.append(f'<ul style="{P}; padding-left: 22px">' + ''.join(f'<li style="margin-bottom: 8px">{inline(l[2:])}</li>' for l in block) + '</ul>')
        elif re.match(r'\d+\. ', first):
            out.append(f'<ol style="{P}; padding-left: 24px">' + ''.join(f'<li style="margin-bottom: 8px">{inline(re.sub(r"^\d+\. ", "", l))}</li>' for l in block) + '</ol>')
        elif first.startswith('> '):
            out.append(f'<blockquote style="margin: 0 0 22px; padding: 18px 22px; border-left: 4px solid #8FD14F; background: #FBFAF7; border-radius: 0 14px 14px 0; font-size: 18px; line-height: 1.65">{inline(" ".join(l[2:] for l in block))}</blockquote>')
        else:
            out.append(f'<p style="{P}">{inline(" ".join(block))}</p>')
        block.clear()
    for line in body.splitlines():
        s = line.rstrip()
        if not s:
            flush(); continue
        if s.startswith('#'):
            flush(); block.append(s); flush(); continue
        block.append(s)
    flush()
    return autolink('\n'.join(out))

def nice(d):
    return f'{d.day} {d.strftime("%B %Y")}'

def read_minutes(body):
    return max(2, round(len(re.findall(r'\w+', body)) / 200))

def head(title, desc, url, og_type='website', extra=''):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#F7F3EA">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="en_IN">
<meta property="og:site_name" content="Kuriosity">
<link rel="alternate" type="application/rss+xml" title="Kuriosity blog" href="{BASE}/blog/feed.xml">
{favicon}
{head_shared}
{extra}</head>
<body>
<!-- Google Tag Manager (noscript) -->
<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-N7GFPTZM" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<!-- End Google Tag Manager (noscript) -->
<div style="font-family: Inter, 'Noto Sans Telugu', system-ui, sans-serif; color: {INK}; background: #F7F3EA; min-height: 100vh">

{nav()}
'''

CTA = f'''<aside style="margin: 48px 0 0; background: #8FD14F; border-radius: 24px; padding: clamp(24px, 4vw, 40px)">
<div style="font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: clamp(24px, 3vw, 32px); letter-spacing: -0.02em; line-height: 1.1">Want this done for your business?</div>
<p style="font-size: 17px; line-height: 1.6; margin: 12px 0 20px; max-width: 560px">Kuriosity is a <a href="/" style="color: {INK}; font-weight: 600">digital marketing agency in Hyderabad</a> for small and local businesses. Ask for a free mini audit of your social media, ads and Google presence.</p>
<a href="/#contact" class="nb-btn" style="display: inline-block; text-decoration: none; background: {INK}; color: #FFFFFF; padding: 15px 24px; border-radius: 999px; font-weight: 600">Get a free audit</a>
</aside>'''

def card(p, big=False):
    return f'''<a href="/blog/{p["slug"]}" class="nb-card" style="background: #FBFAF7; border: 1px solid #E2DED6; border-radius: 20px; padding: 28px; display: flex; flex-direction: column; gap: 12px; text-decoration: none; color: {INK}">
<div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center; font-size: 14px; color: #5D606A"><span style="background: #E4F5D4; color: {LEAF}; font-weight: 600; padding: 5px 12px; border-radius: 999px">{html.escape(p["tag"])}</span><time datetime="{p["date"]}">{nice(p["date"])}</time></div>
<h{"2" if big else "3"} style="font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: {"clamp(26px, 3vw, 36px)" if big else "23px"}; line-height: 1.15; letter-spacing: -0.02em; margin: 4px 0 0">{html.escape(p["title"])}</h{"2" if big else "3"}>
<p style="font-size: 16px; line-height: 1.6; color: #4A4D55; margin: 0">{html.escape(p["description"])}</p>
<span style="margin-top: auto; font-weight: 600; font-size: 15px; color: {LEAF}">Read · {read_minutes(p["body"])} min →</span>
</a>'''

def post_page(p, posts):
    url = f'{BASE}/blog/{p["slug"]}'
    title = f'{p["title"]} | Kuriosity Blog'
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p['title'], "description": p['description'],
          "datePublished": p['date'].isoformat(), "dateModified": p['date'].isoformat(), "mainEntityOfPage": url,
          "author": {"@type": "Organization", "name": "Kuriosity", "url": BASE + '/'},
          "publisher": {"@type": "Organization", "name": "Kuriosity", "url": BASE + '/'}, "inLanguage": "en-IN"}
    if p.get('keyword'):
        ld['keywords'] = p['keyword']
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + '/'},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": BASE + '/blog'},
        {"@type": "ListItem", "position": 3, "name": p['title'], "item": url}]}
    extra = (f'<meta property="article:published_time" content="{p["date"].isoformat()}">\n'
             f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
             f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>\n')
    srcs = ''
    if p['sources']:
        srcs = f'<section style="margin-top: 40px; padding-top: 24px; border-top: 1px solid #D6D1C7"><h2 style="font-family: \'Space Grotesk\', sans-serif; font-size: 18px; font-weight: 600; margin: 0 0 10px">Sources</h2><ul style="margin: 0; padding-left: 20px; font-size: 15px; line-height: 1.7; color: #4A4D55">' + \
               ''.join(f'<li>{inline(s)}</li>' for s in p['sources']) + '</ul></section>'
    more = [q for q in posts if q['slug'] != p['slug']][:3]
    more_html = ''
    if more:
        more_html = f'''<section style="max-width: 1240px; margin: 0 auto; padding: clamp(56px, 8vw, 100px) 24px 0">
<h2 style="font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: clamp(28px, 3.4vw, 40px); letter-spacing: -0.02em; margin: 0 0 28px">More from the blog</h2>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px">{"".join(card(q) for q in more)}</div>
</section>'''
    return head(title, p['description'], url, 'article', extra) + f'''
<main>
<article style="max-width: 760px; margin: 0 auto; padding: clamp(40px, 7vw, 88px) 24px 0">
<nav aria-label="Breadcrumb" style="font-size: 14px; color: #5D606A"><a href="/" style="color: #5D606A">Home</a> / <a href="/blog" style="color: #5D606A">Blog</a></nav>
<div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 24px; font-size: 14px; color: #5D606A"><span style="background: #E4F5D4; color: {LEAF}; font-weight: 600; padding: 5px 12px; border-radius: 999px">{html.escape(p["tag"])}</span><time datetime="{p["date"]}">{nice(p["date"])}</time><span>· {read_minutes(p["body"])} min read</span></div>
<h1 style="font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: clamp(36px, 5.4vw, 62px); line-height: 1.02; letter-spacing: -0.035em; margin: 18px 0 20px">{html.escape(p["title"])}</h1>
<p style="font-size: 21px; line-height: 1.55; color: #4A4D55; margin: 0 0 36px">{html.escape(p["description"])}</p>
{md(p["body"])}
{srcs}
{CTA}
</article>
{more_html}
</main>
<div style="height: clamp(64px, 9vw, 120px)"></div>
{footer}</body>
</html>
'''

def blog_index(posts):
    url = f'{BASE}/blog'
    title = 'Digital Marketing Blog: Weekly Updates for Hyderabad Businesses | Kuriosity'
    desc = 'Weekly digital marketing news in plain language: Google, Instagram, Meta and Google Ads updates, SEO tips and what they mean for small businesses in Hyderabad and India.'
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Kuriosity Blog", "url": url, "description": desc,
          "publisher": {"@type": "Organization", "name": "Kuriosity", "url": BASE + '/'},
          "blogPost": [{"@type": "BlogPosting", "headline": p['title'], "url": f'{BASE}/blog/{p["slug"]}', "datePublished": p['date'].isoformat()} for p in posts[:10]]}
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
    first, rest = (posts[0], posts[1:]) if posts else (None, [])
    return head(title, desc, url, 'website', extra) + f'''
<main>
<section style="max-width: 1240px; margin: 0 auto; padding: clamp(48px, 8vw, 104px) 24px 0">
<nav aria-label="Breadcrumb" style="font-size: 14px; color: #5D606A"><a href="/" style="color: #5D606A">Home</a> / <span>Blog</span></nav>
<div style="display: inline-flex; align-items: center; gap: 10px; margin-top: 24px; padding: 8px 14px; border: 1px solid #D6D1C7; border-radius: 999px; font-size: 14px; font-weight: 500; background: #FBFAF7"><span style="width: 8px; height: 8px; border-radius: 50%; background: #8FD14F"></span>New post every week</div>
<h1 style="font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: clamp(42px, 6.6vw, 88px); line-height: 0.98; letter-spacing: -0.04em; margin: 24px 0 0; max-width: 980px">The Kuriosity blog.<br><span style="color: {LEAF}">What changed in digital marketing this week.</span></h1>
<p style="font-size: clamp(18px, 1.6vw, 21px); line-height: 1.55; color: #4A4D55; margin: 28px 0 0; max-width: 640px">Google, Instagram, Meta and Google Ads change all the time. Every week we pick what matters, explain it in plain language and tell you what to do about it.</p>
</section>
<section style="max-width: 1240px; margin: 0 auto; padding: 48px 24px 0">
{card(first, big=True) if first else '<p>First post coming soon.</p>'}
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin-top: 16px">{"".join(card(p) for p in rest)}</div>
<p style="margin: 28px 0 0; font-size: 15px; color: #5D606A">Follow along with the <a href="/blog/feed.xml" style="color: {LEAF}">RSS feed</a>.</p>
</section>
</main>
<div style="height: clamp(64px, 9vw, 120px)"></div>
{footer}</body>
</html>
'''

def feed(posts):
    items = ''.join(f'''<item><title>{html.escape(p["title"])}</title><link>{BASE}/blog/{p["slug"]}</link><guid>{BASE}/blog/{p["slug"]}</guid><pubDate>{p["date"].strftime("%a, %d %b %Y")} 09:00:00 +0530</pubDate><description>{html.escape(p["description"])}</description></item>\n''' for p in posts[:20])
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>Kuriosity Blog</title><link>{BASE}/blog</link><description>Weekly digital marketing updates for small businesses in Hyderabad and India.</description><language>en-in</language>
{items}</channel></rss>
'''

def home_box(posts):
    if not posts:
        return ''
    cards = ''.join(card(p) for p in posts[:3])
    return f'''<!-- BLOG:START (written by tools/build_blog.py, do not edit by hand) -->
<section id="blog" style="max-width: 1240px; margin: 0 auto; padding: clamp(72px, 10vw, 140px) 24px 0">
<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 24px; margin-bottom: 40px">
<div>
<div style="font-size: 14px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; color: {LEAF}">From the blog</div>
<h2 style="font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: clamp(34px, 4.4vw, 60px); line-height: 1.02; letter-spacing: -0.03em; margin: 14px 0 0; max-width: 680px">This week in digital marketing.</h2>
</div>
<a href="/blog" style="font-weight: 600; font-size: 16px; color: {LEAF}; text-decoration: none">All posts →</a>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px">{cards}</div>
</section>
<!-- BLOG:END -->'''

def main():
    posts = sorted((parse(os.path.join(POSTS_DIR, f)) for f in os.listdir(POSTS_DIR) if f.endswith('.md')),
                   key=lambda p: (p['date'], p['slug']), reverse=True)
    today = date.today()
    posts = [p for p in posts if p['date'] <= today]  # a post dated in the future waits for its day
    for p in posts:  # titles and descriptions become link cards on the home page and blog, so keep them positive
        bad = NEGATIVE.search(p['title'] + ' ' + p['description'])
        if bad:
            print(f'WARNING: {p["slug"]}: title/description has the negative word "{bad.group(0)}". Its card links to the post, so reword it.')
    out = os.path.join(ROOT, 'blog')
    os.makedirs(out, exist_ok=True)
    keep = {f'{p["slug"]}.html' for p in posts} | {'index.html', 'feed.xml'}
    for f in os.listdir(out):
        if f.endswith('.html') and f not in keep:
            os.remove(os.path.join(out, f))
    for p in posts:
        open(os.path.join(out, f'{p["slug"]}.html'), 'w', encoding='utf-8').write(post_page(p, posts))
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(blog_index(posts))
    open(os.path.join(out, 'feed.xml'), 'w', encoding='utf-8').write(feed(posts))

    latest = posts[0]['date'].isoformat() if posts else today.isoformat()
    sm_path = os.path.join(ROOT, 'sitemap.xml')
    old = dict(re.findall(r'<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>', open(sm_path).read())) if os.path.exists(sm_path) else {}
    def lastmod(u):
        if u == 'blog':
            return latest
        d = old.get(f'{BASE}/{u}', today.isoformat())
        return max(d, latest) if u == '' else d  # the home page shows the latest posts
    rows = [(f'{BASE}/{u}', lastmod(u)) for u in SITE_PAGES]
    rows += [(f'{BASE}/blog/{p["slug"]}', p['date'].isoformat()) for p in posts]
    open(sm_path, 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in rows) + '</urlset>\n')

    # Home page "From the blog" box, just before the FAQ.
    global idx
    box = home_box(posts)
    if '<!-- BLOG:START' in idx:
        idx = re.sub(r'<!-- BLOG:START.*?<!-- BLOG:END -->', lambda m: box, idx, flags=re.S)
    else:
        idx = idx.replace('<!-- FAQ -->', box + '\n\n<!-- FAQ -->', 1)
    open(idx_path, 'w', encoding='utf-8').write(idx)
    print(f'Built {len(posts)} posts:', ', '.join(p['slug'] for p in posts))

if __name__ == '__main__':
    main()
