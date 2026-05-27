from pathlib import Path
from pprint import pprint
import markdown
import frontmatter
from pybtex.database import parse_file
from bs4 import BeautifulSoup
import json

# === PATHS ====================================================================

CONTENT_DIR = Path("content")
PAGES_DIR = CONTENT_DIR / "pages"
NEWS_DIR = CONTENT_DIR / "news"
BIB_FILE = CONTENT_DIR / "publications.bib"
MEMBERS_DIR = CONTENT_DIR / "members"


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
    entries = dict()
    for key in bib_data.entries:
        entries[key] = {
            "bibtex": bib_data.entries[key].to_string("bibtex"),
            "title": bib_data.entries[key].fields.get("title", ""),
            "year": bib_data.entries[key].fields.get("year", ""),
            "journal": bib_data.entries[key].fields.get("journal", ""),
            "doi": bib_data.entries[key].fields.get("doi", ""),
            "authors": [
                author_name(name)
                for name in bib_data.entries[key].persons.get("author", [])
            ],
        }

    return entries


def author_name(author):
    """
    Restituisce il nome completo di un autore pybtex.
    """
    author_str = str(author)
    # replace \'{_} with accented characters
    author_str = (
        author_str.replace("\\'{a}", "á")
        .replace("\\'{e}", "é")
        .replace("\\'{i}", "í")
        .replace("\\'{o}", "ó")
        .replace("\\'{u}", "ú")
    )
    # replace \`{_} with accented characters
    author_str = (
        author_str.replace("\\`{a}", "à")
        .replace("\\`{e}", "è")
        .replace("\\`{i}", "ì")
        .replace("\\`{o}", "ò")
        .replace("\\`{u}", "ù")
    )
    return " ".join(author_str.split(", ")[::-1])


# === MEMBERS ======================================================================
def load_members():
    """
    Carica il file members.json e restituisce la lista dei membri.
    """
    main_file = MEMBERS_DIR / "main.json"
    post_doc_file = MEMBERS_DIR / "post-doc.json"
    phd_file = MEMBERS_DIR / "phd.json"
    alumni_file = MEMBERS_DIR / "alumni.json"

    if not main_file.exists():
        raise FileNotFoundError("members/main.json non trovato")
    if not post_doc_file.exists():
        raise FileNotFoundError("members/post-doc.json non trovato")
    if not phd_file.exists():
        raise FileNotFoundError("members/phd.json non trovato")
    if not alumni_file.exists():
        raise FileNotFoundError("members/alumni.json non trovato")

    with open(main_file, "r", encoding="utf-8") as f:
        main_members = json.load(f)
    with open(post_doc_file, "r", encoding="utf-8") as f:
        post_doc_members = json.load(f)
    with open(phd_file, "r", encoding="utf-8") as f:
        phd_members = json.load(f)
    with open(alumni_file, "r", encoding="utf-8") as f:
        alumni_members = json.load(f)

    print(alumni_members)

    return {
        "main": main_members,
        "post-doc": post_doc_members,
        "phd": phd_members,
        "alumni": alumni_members,
    }


# === UTILITY ===================================================================


def list_pages():
    """
    Ritorna la lista dei file nella cartella pages senza estensione.
    Utile per generare navigation dinamica in futuro.
    """
    return [f.stem for f in PAGES_DIR.glob("*.md")]


def process_html(html: str, skip_list_style: bool = False) -> str:
    """
    This function takes an HTML string, parses it with BeautifulSoup, and adds custom CSS classes to header tags (h1, h2, h3, h4) for styling purposes.
    It then returns the modified HTML as a string.
    """

    soup = BeautifulSoup(html, "html.parser")

    # Header styling
    header_classes = {
        "h1": "text-4xl font-bold mt-6 mb-4",
        "h2": "text-3xl font-semibold mt-5 mb-3",
        "h3": "text-2xl font-semibold mt-4 mb-2",
        "h4": "text-xl font-semibold mt-3 mb-2",
    }

    for tag_name, classes in header_classes.items():
        for tag in soup.find_all(tag_name):
            if "class" in tag.attrs:
                tag["class"].append(classes)
            else:
                tag["class"] = classes

    # add list-disc and list-inside to all ul, ecept for the base template (already styled)
    if not skip_list_style:
        for ul in soup.find_all("ul"):
            if "class" in ul.attrs:
                ul["class"].append("list-disc")
                ul["class"].append("list-inside")
            else:
                ul["class"] = "list-disc list-inside"

    # link styling only for links inside post content (not nav/header/footer or headings)
    link_classes = ["text-blue-600", "hover:underline"]
    for a in soup.find_all("a"):

        # skip links in navigation, header, footer, heading tags
        if a.find_parent(["nav", "header", "footer", "h1", "h2", "h3", "h4"]):
            continue

        if "class" in a.attrs:
            if isinstance(a["class"], list):
                a["class"].extend(link_classes)
            else:
                a["class"] = [a["class"]] + link_classes
        else:
            a["class"] = link_classes

    return str(soup)
