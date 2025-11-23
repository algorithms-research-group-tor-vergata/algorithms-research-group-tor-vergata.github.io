from pathlib import Path
import markdown
import frontmatter
from pybtex.database import parse_file

# === PATHS ====================================================================

CONTENT_DIR = Path("content")
PAGES_DIR = CONTENT_DIR / "pages"
NEWS_DIR = CONTENT_DIR / "news"
BIB_FILE = CONTENT_DIR / "publications.bib"


# === MARKDOWN RENDERING ========================================================


def load_markdown(path: Path):
    """
    Legge un file markdown con front matter.
    Restituisce (metadata, html).
    """
    if not path.exists():
        raise FileNotFoundError(f"Markdown file not found: {path}")

    post = frontmatter.load(path)

    html = markdown.markdown(
        post.content, extensions=["fenced_code", "tables", "toc", "codehilite"]
    )

    return post.metadata, html


def load_page(name: str):
    """
    Carica una pagina da content/pages/<name>.md
    """
    path = PAGES_DIR / f"{name}.md"
    metadata, html = load_markdown(path)
    return {
        "name": name,
        "metadata": metadata,
        "html": html,
    }


# === NEWS ======================================================================


def load_all_news():
    """
    Carica tutte le news, ordina per 'date' discendente.
    Restituisce una lista di dizionari:
    [
        { "metadata": {...}, "html": "...", "filename": "xxx.md" },
        ...
    ]
    """
    news_items = []

    for md_file in NEWS_DIR.glob("*.md"):
        metadata, html = load_markdown(md_file)
        preview = extract_preview(html)

        if metadata.get("draft", False):
            continue  # Salta le news in bozza

        news_items.append(
            {
                "metadata": metadata,
                "html": html,
                "preview": preview,
                "filename": md_file.name,
                "id": md_file.stem,
            }
        )

    # Ordina per data (stringa ISO), discendente
    news_items.sort(key=lambda x: x["metadata"].get("date", ""), reverse=True)

    return news_items


def extract_preview(html: str):
    """
    Estrae la preview da un HTML generato da markdown.
    Tag speciale: <!--more-->
    Se non presente: primi 200 caratteri.
    """
    marker = "<!--more-->"
    if marker in html:
        return html.split(marker)[0]
    return html[:200] + "..."


def load_news(news_id: str):
    """
    Carica una singola news dato l'ID (nome file senza estensione).
    Restituisce un dizionario con metadata e html.
    """
    path = NEWS_DIR / f"{news_id}.md"
    metadata, html = load_markdown(path)

    if metadata.get("draft", False):
        raise FileNotFoundError(f"News '{news_id}' is marked as draft.")

    return {
        "id": news_id,
        "metadata": metadata,
        "html": html,
    }


# === PUBLICATIONS ==============================================================


def load_publications():
    """
    Legge il file BibTeX e restituisce un dict pybtex.
    """
    if not BIB_FILE.exists():
        raise FileNotFoundError("publications.bib non trovato")

    bib_data = parse_file(str(BIB_FILE))
    return bib_data.entries


# === UTILITY ===================================================================


def list_pages():
    """
    Ritorna la lista dei file nella cartella pages senza estensione.
    Utile per generare navigation dinamica in futuro.
    """
    return [f.stem for f in PAGES_DIR.glob("*.md")]
