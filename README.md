# Kuriosity

Landing page for Kuriosity, a digital marketing studio. Ask more. Grow more.

This is a simple one-page website (`index.html`). It is hosted for free on Vercel.

Words in [BRACKETS], like [YOUR PRICE] and [CITY], are placeholders to fill in later.

## Blog (new post every week)

- Live at `/blog`. Posts are simple text files in `_blog/posts/` (one `.md` file per post; the file name becomes the web address).
- To add a post: copy an existing file, change the top part (title, date, description, tag, sources) and the text, then run `python3 tools/build_blog.py`. It rebuilds the blog pages, the RSS feed, `sitemap.xml` and the "From the blog" box on the home page.
- The first mention of keywords like "Google Ads", "local SEO" or "social media management" is linked to the matching service page automatically (list in `KEYWORD_LINKS` inside `tools/build_blog.py`).
- Links never go in anything negative: a paragraph or bullet with words like lose, drop, penalty, risk, warning, spam or myth gets no automatic links (list in `NEGATIVE`).
- A post with a future date waits: it only appears once the script runs on or after that date.
