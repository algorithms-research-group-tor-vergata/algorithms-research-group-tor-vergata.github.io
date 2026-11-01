"""Render templates and check the generated site's local links and resources."""

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError, select_autoescape

from .content import ContentError, site_url


def make_environment(root: Path, base_path: str) -> Environment:
    env = Environment(
        loader=FileSystemLoader(root / "templates"), autoescape=select_autoescape(("html", "xml")),
        undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True,
    )
    env.globals["url"] = lambda path: site_url(path, base_path)
    env.globals["static_url"] = lambda path: site_url("/static/" + path.lstrip("/"), base_path)
    # English names keep the output independent of the host locale.
    months = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
    env.filters["format_date"] = lambda value: f"{months[value.month - 1]} {value.day}, {value.year}"
    return env


def render_pages(root: Path, destination: Path, pages: list, common: dict, base_path: str) -> None:
    env = make_environment(root, base_path)
    for page in pages:
        try:
            html = env.get_template(page.template).render(**common, page=page, active_section=page.active_section, **page.context)
        except TemplateError as exc:
            raise ContentError(f"{page.source} ({page.template}, {page.url}): {exc}") from exc
        target = destination / page.output_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")


class _Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        for name in ("href", "src", "poster", "data"):
            if name not in attrs or not attrs[name] or (name == "data" and tag != "object"):
                continue
            resource = name in ("src", "poster", "data") or (tag == "link" and attrs.get("rel", "") != "canonical")
            self.links.append((attrs[name], resource))
        # URLs in srcset are followed by an optional descriptor (1x, 640w).
        expecting_url = True
        for token in attrs.get("srcset", "").split():
            if expecting_url:
                self.links.append((token.rstrip(","), True))
            expecting_url = token.endswith(",")


def validate_output(destination: Path, base_path: str) -> None:
    """Check local pages, files and fragments without external network requests."""
    destination = destination.resolve()
    documents = {}
    for path in sorted(destination.rglob("*.html")):
        document = _Document()
        document.feed(path.read_text(encoding="utf-8"))
        documents[path] = document
    errors = []

    def check_reference(source: Path, value: str, resource: bool) -> None:
        label = source.relative_to(destination)
        try:
            parsed = urlsplit(value)
        except ValueError:
            errors.append(f"{label}: malformed URL: {value}")
            return
        if parsed.scheme or parsed.netloc:
            if resource and parsed.scheme != "data":
                errors.append(f"{label}: resource must be local: {value}")
            return
        path = unquote(parsed.path)
        if path.startswith("/"):
            if base_path and not path.startswith(base_path + "/"):
                errors.append(f"{label}: link is outside base_path: {value}")
                return
            path = path[len(base_path):] if base_path else path
            target = destination / path.lstrip("/")
        else:
            target = source.parent / path if path else source
        target = target.resolve()
        if not target.is_relative_to(destination):
            errors.append(f"{label}: link escapes output: {value}")
            return
        if target.is_dir():
            target /= "index.html"
        if not target.is_file():
            errors.append(f"{label}: missing internal target: {value}")
        elif parsed.fragment and target in documents and unquote(parsed.fragment) not in documents[target].ids:
            errors.append(f"{label}: missing anchor: {value}")

    for source, document in documents.items():
        for value, resource in document.links:
            check_reference(source, value, resource)
    for css in (destination / "static").rglob("*.css"):
        text = re.sub(r"/\*.*?\*/", "", css.read_text(encoding="utf-8"), flags=re.S)
        references = re.findall(r"url\(\s*['\"]?([^)'\"]+?)['\"]?\s*\)", text, flags=re.I)
        references += re.findall(r"@import\s+['\"]([^'\"]+)['\"]", text, flags=re.I)
        for value in references:
            check_reference(css, value.strip(), True)
    if errors:
        unique = list(dict.fromkeys(errors))
        suffix = f"\n… and {len(unique) - 12} more errors" if len(unique) > 12 else ""
        raise ContentError("Generated link/resource validation failed:\n" + "\n".join(unique[:12]) + suffix)
