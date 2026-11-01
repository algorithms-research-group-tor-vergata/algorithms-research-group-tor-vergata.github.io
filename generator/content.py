"""Read trusted local content and normalize it before rendering."""

import json
import re
import unicodedata
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import frontmatter
import markdown
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor
from pybtex.database import parse_file
from pybtex.richtext import Text


class ContentError(ValueError):
    """An actionable error in a source file or generated page."""


def required_text(data: dict, key: str, source: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ContentError(f"{source}: '{key}' must be a non-empty string")
    return value.strip()


def optional_text(data: dict, key: str, source: Path, default: str = "") -> str:
    value = data.get(key, default)
    if value is None:
        return default
    if not isinstance(value, str):
        raise ContentError(f"{source}: '{key}' must be a string")
    return value.strip()


def normalize_base_path(value: str) -> str:
    if not isinstance(value, str):
        raise ContentError("site.toml: base_path must be a string")
    if value in ("", "/"):
        return ""
    parts = value.strip("/").split("/")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in parts):
        raise ContentError("base_path must be a path such as /group/ without dots, queries or fragments")
    return "/" + "/".join(parts)


def site_url(path: str, base_path: str = "") -> str:
    """Prefix site-root paths; leave external URLs and fragments unchanged."""
    if path.startswith("/") and not path.startswith("//"):
        return base_path + path
    return path


def slugify(value: str) -> str:
    plain = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def valid_slug(value: str, source: Path, *, nested: bool = False) -> str:
    pattern = r"[a-z0-9]+(?:[-/][a-z0-9]+)*" if nested else r"[a-z0-9]+(?:-[a-z0-9]+)*"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ContentError(f"{source}: invalid slug {value!r}; use lowercase words separated by hyphens")
    return value


class _MarkdownLinks(Treeprocessor):
    def __init__(self, md, base_path):
        super().__init__(md)
        self.base_path = base_path

    def run(self, root):
        for element in root.iter():
            for attribute in ("href", "src"):
                if attribute in element.attrib:
                    element.set(attribute, site_url(element.get(attribute), self.base_path))


class _SiteLinks(Extension):
    def __init__(self, base_path):
        self.base_path = base_path
        super().__init__()

    def extendMarkdown(self, md):
        md.treeprocessors.register(_MarkdownLinks(md, self.base_path), "site_links", 0)


def render_markdown(text: str, base_path: str = "") -> str:
    return markdown.markdown(text, extensions=["extra", "toc", _SiteLinks(base_path)], output_format="html")


class _PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def summary_from_markdown(text: str) -> str:
    """A plain-text fallback: never truncate rendered HTML."""
    opening = text.split("<!--more-->", 1)[0].strip().split("\n\n", 1)[0]
    parser = _PlainText()
    parser.feed(render_markdown(opening))
    words = " ".join(parser.parts).split()
    return " ".join(words[:40]) + ("…" if len(words) > 40 else "")


def read_markdown(path: Path):
    try:
        post = frontmatter.loads(path.read_text(encoding="utf-8"))
        return dict(post.metadata), post.content
    except Exception as exc:
        raise ContentError(f"{path}: cannot read Markdown/front matter: {exc}") from exc


def load_pages(root: Path, base_path: str) -> list[dict]:
    directory = root / "content" / "pages"
    pages = []
    for path in sorted(directory.rglob("*.md")):
        metadata, body = read_markdown(path)
        name = path.relative_to(directory).with_suffix("").as_posix()
        slug = valid_slug(metadata.get("slug", name), path, nested=True)
        pages.append({
            "title": required_text(metadata, "title", path),
            "description": optional_text(metadata, "description", path, summary_from_markdown(body)),
            "url": "/" if slug == "index" else f"/{slug}/",
            "html": render_markdown(body, base_path), "metadata": metadata, "source": str(path),
        })
    if not any(page["url"] == "/" for page in pages):
        raise ContentError(f"{directory / 'index.md'}: a home page is required")
    return pages


def parse_date(value, path: Path) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ContentError(f"{path}: 'date' must be a valid date in YYYY-MM-DD format")


def load_news(root: Path, base_path: str, include_drafts: bool) -> list[dict]:
    items, seen, tag_slugs = [], {}, {}
    for path in sorted((root / "content" / "news").glob("*.md")):
        metadata, body = read_markdown(path)
        draft = metadata.get("draft", False)
        if not isinstance(draft, bool):
            raise ContentError(f"{path}: 'draft' must be true or false, without quotes")
        if draft and not include_drafts:
            continue
        title = required_text(metadata, "title", path)
        published = parse_date(metadata.get("date"), path)
        slug = valid_slug(metadata.get("slug", path.stem), path)
        if slug in seen:
            raise ContentError(f"{path}: duplicate news slug '{slug}' (also in {seen[slug]})")
        seen[slug] = path
        tags = metadata.get("tags", [])
        if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag.strip() for tag in tags):
            raise ContentError(f"{path}: 'tags' must be a list of non-empty strings")
        links, seen_tags = [], set()
        for tag in dict.fromkeys(tag.strip() for tag in tags):
            tag_slug = slugify(tag)
            if not tag_slug:
                raise ContentError(f"{path}: tag {tag!r} needs at least one Latin letter or digit")
            previous = tag_slugs.setdefault(tag_slug, tag)
            if previous.casefold() != tag.casefold():
                raise ContentError(f"{path}: tags '{previous}' and '{tag}' have the same URL slug")
            if tag_slug in seen_tags:
                continue
            seen_tags.add(tag_slug)
            links.append({"label": previous, "slug": tag_slug, "url": f"/news/tags/{tag_slug}/"})
        items.append({
            "title": title, "date": published, "slug": slug, "url": f"/news/{slug}/",
            "summary": optional_text(metadata, "summary", path, summary_from_markdown(body)),
            "html": render_markdown(body.replace("<!--more-->", ""), base_path),
            "tags": [link["label"] for link in links], "tag_links": links,
            "author": optional_text(metadata, "author", path), "draft": draft, "source": str(path),
        })
    return sorted(items, key=lambda item: (item["date"], item["slug"]), reverse=True)


def _external_url(value: str, path: Path, field: str) -> str:
    if value:
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ContentError(f"{path}: '{field}' must be a complete http(s) URL")
    return value


def load_members(root: Path, group_ids: set[str]) -> list[dict]:
    path = root / "content" / "members.json"
    try:
        members = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ContentError(f"{path}: {exc}") from exc
    if not isinstance(members, list):
        raise ContentError(f"{path}: expected a list of people")
    normalized, seen = [], set()
    for raw in members:
        if not isinstance(raw, dict):
            raise ContentError(f"{path}: each person must be an object")
        person = {key: required_text(raw, key, path) for key in ("id", "name", "role", "group", "bio")}
        valid_slug(person["id"], path)
        if person["id"] in seen:
            raise ContentError(f"{path}: duplicate member id '{person['id']}'")
        seen.add(person["id"])
        if person["group"] not in group_ids:
            raise ContentError(f"{path}: unknown member group '{person['group']}'")
        for field in ("email", "website", "photo", "affiliation"):
            person[field] = optional_text(raw, field, path)
        _external_url(person["website"], path, "website")
        if person["email"] and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", person["email"]):
            raise ContentError(f"{path}: invalid email for {person['name']}")
        if person["photo"]:
            static = (root / "static").resolve()
            photo = (static / person["photo"]).resolve()
            if not photo.is_relative_to(static) or not photo.is_file():
                raise ContentError(f"{path}: missing or invalid photo '{person['photo']}' for {person['name']}")
        normalized.append(person)
    return normalized


def _plain_latex(value: str) -> str:
    return Text.from_latex(value).render_as("text")


def _author_name(person) -> str:
    parts = person.first_names + person.middle_names + person.prelast_names + person.last_names
    name = _plain_latex(" ".join(parts))
    if person.lineage_names:
        name += ", " + _plain_latex(" ".join(person.lineage_names))
    return name


def load_publications(root: Path) -> list[dict]:
    path = root / "content" / "publications.bib"
    try:
        bibliography = parse_file(str(path))
    except Exception as exc:
        raise ContentError(f"{path}: cannot read BibTeX: {exc}") from exc
    publications = []
    for key, entry in bibliography.entries.items():
        fields = entry.fields
        title = _plain_latex(required_text(fields, "title", path))
        try:
            year = int(fields.get("year", ""))
            if not 1000 <= year <= 9999:
                raise ValueError
        except (ValueError, TypeError):
            raise ContentError(f"{path}: publication '{key}' needs a four-digit year") from None
        doi = fields.get("doi", "").strip()
        doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi, flags=re.I)
        arxiv = fields.get("eprint", "").strip() if fields.get("archiveprefix", "").lower() == "arxiv" else ""
        link = fields.get("url", "").strip()
        if not arxiv and "arxiv.org/abs/" in link:
            arxiv = link.split("/abs/", 1)[1]
        link = link or (f"https://doi.org/{doi}" if doi else f"https://arxiv.org/abs/{arxiv}" if arxiv else "")
        code_url = fields.get("code_url", fields.get("code", "")).strip()
        _external_url(link, path, f"url for '{key}'")
        _external_url(code_url, path, f"code_url for '{key}'")
        venue = fields.get("journal") or fields.get("booktitle") or ("arXiv" if arxiv else "Preprint" if entry.type == "misc" else "")
        publications.append({
            "id": key, "title": title, "authors": [_author_name(person) for person in entry.persons.get("author", [])],
            "year": year, "venue": _plain_latex(venue), "type": entry.type,
            "url": link, "doi": doi, "arxiv": arxiv, "code_url": code_url,
            "bibtex": entry.to_string("bibtex"), "slug": slugify(key),
        })
    return sorted(publications, key=lambda item: (-item["year"], item["title"].casefold()))
