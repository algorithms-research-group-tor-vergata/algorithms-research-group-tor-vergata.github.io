"""Build in staging; replace the previous output only after validation."""

import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from shutil import copytree, rmtree
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from .content import ContentError, load_members, load_news, load_pages, load_publications, normalize_base_path, optional_text, required_text, valid_slug
from .pages import make_pages, shared_context
from .render import render_pages, validate_output


@dataclass(frozen=True)
class BuildResult:
    output: Path | None
    page_count: int
    asset_count: int


def load_config(root: Path, site_url: str | None = None) -> dict:
    path = root / "site.toml"
    try:
        with path.open("rb") as stream:
            config = tomllib.load(stream)
    except (OSError, ValueError) as exc:
        raise ContentError(f"{path}: {exc}") from exc
    site = config.get("site")
    if not isinstance(site, dict):
        raise ContentError(f"{path}: a [site] table is required")
    if site_url is not None:
        site["url"] = site_url
    for field in ("name", "full_name", "description", "affiliation", "affiliation_url", "location"):
        site[field] = required_text(site, field, path)
    site["url"] = optional_text(site, "url", path).rstrip("/")
    site["email"] = optional_text(site, "email", path)
    for field in ("url", "affiliation_url"):
        if site[field]:
            try:
                parsed = urlsplit(site[field])
            except ValueError as exc:
                raise ContentError(f"{path}: invalid '{field}' URL: {exc}") from exc
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ContentError(f"{path}: '{field}' must be a complete http(s) URL")
            if field == "url" and (parsed.path or parsed.query or parsed.fragment):
                raise ContentError(f"{path}: 'url' must contain only the public origin; use 'base_path' for a subdirectory")
    site["current_year"] = date.today().year
    def table_list(name: str, default: list) -> list:
        entries = config.setdefault(name, default)
        if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
            raise ContentError(f"{path}: '{name}' must be an array of tables ([[{name}]])")
        return entries

    site["navigation"] = table_list("navigation", [])
    for link in site["navigation"]:
        for field in ("label", "url", "section"):
            required_text(link, field, path)
    groups = table_list("member_groups", [
        {"id": "faculty", "label": "Faculty"}, {"id": "postdocs", "label": "Postdoctoral researchers"},
        {"id": "phd", "label": "PhD students"}, {"id": "collaborators", "label": "Collaborators"},
        {"id": "alumni", "label": "Alumni"},
    ])
    seen = set()
    for group in groups:
        required_text(group, "label", path)
        group_id = valid_slug(required_text(group, "id", path), path)
        if group_id in seen:
            raise ContentError(f"{path}: duplicate member group '{group_id}'")
        seen.add(group_id)
    for topic in table_list("research_topics", []):
        for field in ("id", "title", "description", "url"):
            required_text(topic, field, path)
    return config


def _output_path(root: Path, requested: Path | None) -> Path:
    raw = requested if requested is not None else Path("dist")
    raw = raw if raw.is_absolute() else root / raw
    if raw.is_symlink():
        raise ContentError(f"Refusing to replace a symlink output directory: {raw}")
    output = raw.resolve()
    protected = [root / name for name in ("content", "templates", "static", "generator", "tests", "old", ".git", ".agents", ".codex", ".aws")]
    if output == root or output in root.parents or any(output == path or output.is_relative_to(path) for path in protected):
        raise ContentError(f"Output must be separate from source directories: {output}")
    if output.exists():
        if not output.is_dir():
            raise ContentError(f"Output is not a directory: {output}")
        if output != root / "dist" and any(output.iterdir()) and not (output / ".argv-build").is_file():
            raise ContentError(f"Refusing to replace a non-generated directory: {output}; choose an empty output directory")
    return output


def build_site(root: Path, output: Path | None = None, base_path: str | None = None, include_drafts: bool = False, check: bool = False, site_url: str | None = None) -> BuildResult:
    root = root.resolve()
    config = load_config(root, site_url)
    prefix = normalize_base_path(base_path if base_path is not None else config["site"].get("base_path", ""))
    config["site"]["base_path"] = prefix
    content = {
        "pages": load_pages(root, prefix), "news": load_news(root, prefix, include_drafts),
        "people": load_members(root, {group["id"] for group in config["member_groups"]}),
        "publications": load_publications(root),
    }
    pages = make_pages(content)
    common = shared_context(content, config)
    target = _output_path(root, output) if not check else None
    if target:
        target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".argv-build-", dir=target.parent if target else None) as temporary:
        staging_root = Path(temporary)
        stage = staging_root / "site"
        stage.mkdir()
        render_pages(root, stage, pages, common, prefix)
        copytree(root / "static", stage / "static")
        validate_output(stage, prefix)
        asset_count = sum(path.is_file() for path in (stage / "static").rglob("*"))
        (stage / ".argv-build").write_text("Generated by the ARGV static site generator.\n", encoding="utf-8")
        if target:
            previous = staging_root / "previous"
            if target.exists():
                target.rename(previous)
            try:
                stage.rename(target)
            except OSError:
                if previous.exists():
                    previous.rename(target)
                raise
            if previous.exists():
                rmtree(previous)
    return BuildResult(target, len(pages), asset_count)
