from pathlib import Path
from shutil import copytree, rmtree

from flask import render_template

from app import app
from renderer import (
    load_page,
    load_news,
    load_all_news,
    load_publications,
    load_members,
    process_html,
)

DIST_DIR = Path("dist")
DIST_DIR.mkdir(exist_ok=True)


# =============================================================================
# Utility
# =============================================================================


def write_html(relative_path: str, html: str):
    """
    Scrive un file html dentro dist/.
    """

    html = process_html(html)

    output = DIST_DIR / relative_path

    output.parent.mkdir(parents=True, exist_ok=True)

    with open(output, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Generated {output}")


# =============================================================================
# Pages
# =============================================================================


def build_home():
    page = load_page("index")
    news = load_all_news()[:5]

    html = render_template(
        "home.html",
        title=page["metadata"].get("title", "Home"),
        content=page["html"],
        news=news,
    )

    write_html("index.html", html)


def build_members():
    members = load_members()

    html = render_template(
        "members.html",
        members=members["main"],
        post_doc=members["post-doc"],
        phd=members["phd"],
        alumni=members["alumni"],
        title="Members",
    )

    write_html("members/index.html", html)


def build_publications():
    entries = load_publications()

    html = render_template(
        "publications.html",
        entries=entries,
        title="Publications",
    )

    write_html("publications/index.html", html)


def build_news():
    news_items = load_all_news()

    # pagina principale news

    html = render_template(
        "news_page.html",
        items=news_items,
        title="News",
    )

    write_html("news/index.html", html)

    # singole news

    for item in news_items:

        news_id = item["id"]

        page = load_news(news_id)

        html = render_template(
            "news.html",
            metadata=page["metadata"],
            content=page["html"],
        )

        write_html(
            f"news/{news_id}/index.html",
            html,
        )


# =============================================================================
# Static assets
# =============================================================================


def copy_static():
    src = Path("static")
    dst = DIST_DIR / "static"

    if dst.exists():
        rmtree(dst)

    copytree(src, dst)

    print("Copied static assets")


# =============================================================================
# Main
# =============================================================================


def build():
    if DIST_DIR.exists():
        rmtree(DIST_DIR)

    DIST_DIR.mkdir()

    with app.app_context():

        build_home()
        build_members()
        build_publications()
        build_news()

        copy_static()

    print("\nBuild completed successfully.")


if __name__ == "__main__":
    build()
