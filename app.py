from flask import Flask, render_template, abort

# from pathlib import Path
# import markdown
# import frontmatter
# from pybtex.database import parse_file

from renderer import (
    load_page,
    load_news,
    load_all_news,
    load_publications,
    load_members,
    process_html,
)
from pprint import pprint

app = Flask(__name__)

from flask import Flask, render_template, abort
from renderer import (
    load_page,
    load_all_news,
    load_publications,
)

app = Flask(__name__)


# =============================================================================
# ROUTES
# =============================================================================


@app.route("/")
def index():
    try:
        page = load_page("index")
        news = load_all_news()[:5]  # Load latest 5 news items
        return render_template(
            "home.html",
            title=page["metadata"].get("title", "Home"),
            content=page["html"],
            news=news,
        )
    except FileNotFoundError:
        abort(404)


@app.route("/page/<name>")
def page(name):
    try:
        page = load_page(name)
        return render_template(
            "page.html", title=page["metadata"].get("title", name), content=page["html"]
        )
    except FileNotFoundError:
        abort(404)


@app.route("/news")
def news_list():
    items = load_all_news()
    return render_template(
        "news_page.html",
        items=items,
        title="News",
    )


@app.route("/news/<news_id>")
def news(news_id):
    page = load_news(news_id)
    if not page:
        abort(404)

    return render_template(
        "news.html",
        metadata=page["metadata"],
        content=page["html"],
    )


@app.route("/publications")
def publications():
    entries = load_publications()
    return render_template("publications.html", entries=entries, title="Publications")


@app.route("/members")
def members():
    members = load_members()
    return render_template(
        "members.html",
        members=members["main"],
        post_doc=members["post-doc"],
        phd=members["phd"],
        alumni=members["alumni"],
        title="Members",
    )


@app.after_request
def apply_markdown_header_styling(response):
    content_type = response.headers.get("Content-Type", "")

    # Applichiamo SOLO alle pagine HTML (non immagini, CSS, JSON, ecc.)
    if "text/html" in content_type:
        try:
            response.set_data(process_html(response.get_data(as_text=True)))
        except Exception as e:
            print("Errore BS4:", e)

    return response

# not found error handler
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html", title="Page Not Found"), 404

# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    app.run(debug=True)


# CONTENT_DIR = Path("content")
# PAGES_DIR = CONTENT_DIR / "pages"
# NEWS_DIR = CONTENT_DIR / "news"
# BIBFILE = CONTENT_DIR / "publications.bib"


# def render_markdown(path):
#     """Legge file markdown con front matter e lo converte in HTML."""
#     if not path.exists():
#         abort(404)
#     post = frontmatter.load(path)
#     html = markdown.markdown(post.content, extensions=["fenced_code", "tables", "toc"])
#     return post, html


# @app.route("/")
# def index():
#     post, html = render_markdown(PAGES_DIR / "index.md")
#     return render_template("page.html", title=post.get("title"), content=html)


# @app.route("/page/<name>")
# def page(name):
#     post, html = render_markdown(PAGES_DIR / f"{name}.md")
#     return render_template("page.html", title=post.get("title"), content=html)


# @app.route("/news")
# def news_list():
#     news_items = []
#     for file in NEWS_DIR.glob("*.md"):
#         post, html = render_markdown(file)
#         news_items.append((post, html))
#     news_items.sort(key=lambda x: x[0].get("date", ""), reverse=True)
#     return render_template("news.html", items=news_items)


# @app.route("/publications")
# def publications():
#     bib_data = parse_file(str(BIBFILE))
#     entries = bib_data.entries
#     return render_template("publications.html", entries=entries)
