"""End-to-end checks for the static generator, using isolated authoring fixtures.

Run with ``python -m unittest discover -s tests -v``.  These tests need only
the standard library in addition to the generator's normal dependencies.
"""

from __future__ import annotations

import hashlib
import json
import os
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class HTMLReferences(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.resources: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        if tag in {"script", "img", "source", "audio", "video", "iframe"}:
            if attributes.get("src"):
                self.resources.append(attributes["src"])
        if tag == "link" and attributes.get("href"):
            # A canonical URL is metadata, not a remotely loaded resource.
            if attributes.get("rel", "") != "canonical":
                self.resources.append(attributes["href"])


class StaticBuildTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="argv-test-")
        self.addCleanup(self.temporary.cleanup)
        self.workspace = Path(self.temporary.name)
        self.project = self.workspace / "project"
        self.project.mkdir()
        self.unrelated_cwd = self.workspace / "elsewhere"
        self.unrelated_cwd.mkdir()
        for filename in ("build.py", "site.toml"):
            shutil.copy2(PROJECT_ROOT / filename, self.project / filename)
        for directory in ("generator", "templates", "static"):
            shutil.copytree(
                PROJECT_ROOT / directory,
                self.project / directory,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        self.content = self.project / "content"
        (self.content / "pages").mkdir(parents=True)
        (self.content / "news").mkdir()
        self.output = self.project / "dist"
        self.write_fixtures()

    def write_fixtures(self) -> None:
        pages = {
            "index": "---\ntitle: Home\ndescription: A fixture research group.\n---\n\nWe study algorithms.\n",
            "research": (
                "---\ntitle: Research\ndescription: Research topics.\n---\n\n"
                "## Streaming and sketching {#streaming-and-sketching}\n\nDynamic data.\n\n"
                "## Graph algorithms {#graph-algorithms}\n\nGraph problems.\n\n"
                "## Distributed systems {#distributed-systems}\n\nLocal protocols.\n\n"
                "## Blockchain {#blockchain}\n\nDistributed ledgers.\n"
            ),
            "projects": (
                "---\ntitle: Projects\ndescription: Projects under preparation.\n"
                "status: work-in-progress\n---\n\nThis section is being prepared.\n"
            ),
            "contact": "---\ntitle: Contact\ndescription: Contact the group.\n---\n\nContact our department.\n",
        }
        for slug, text in pages.items():
            (self.content / "pages" / f"{slug}.md").write_text(text, encoding="utf-8")
        self.news_path = self.content / "news" / "announcement.md"
        self.news_path.write_text(
            "---\ntitle: A research announcement\ndate: 2025-05-01\n"
            "slug: research-announcement\nsummary: A concise announcement.\n"
            "tags: [algorithms]\nauthor: Jane Doe\ndraft: false\n---\n\n"
            "Read our [research](/research/).\n",
            encoding="utf-8",
        )
        (self.content / "news" / "draft.md").write_text(
            "---\ntitle: An unpublished announcement\ndate: 2025-05-02\n"
            "slug: unpublished-announcement\nsummary: Not published yet.\n"
            "tags: []\ndraft: true\n---\n\nAn unfinished announcement.\n",
            encoding="utf-8",
        )
        self.members_path = self.content / "members.json"
        self.members_path.write_text(
            json.dumps(
                [
                    {
                        "id": "jane-doe",
                        "name": "Jane Doe",
                        "role": "Professor",
                        "group": "faculty",
                        "bio": "Jane studies algorithms.",
                        "email": "jane@example.org",
                        "website": "https://example.org/jane/",
                        "photo": "img/members/base.jpg",
                    }
                ]
            ),
            encoding="utf-8",
        )
        (self.content / "publications.bib").write_text(
            "@inproceedings{conference2025,\n"
            "  title = {A dynamic graph result},\n"
            "  author = {Doe, Jane and Gual\\`{a}, Luciano},\n"
            "  year = {2025},\n"
            "  booktitle = {A Research Conference},\n"
            "  doi = {10.1234/fixture}\n"
            "}\n\n"
            "@misc{preprint2026,\n"
            "  title = {A streaming preprint},\n"
            "  author = {Smith, Alex},\n"
            "  year = {2026},\n"
            "  eprint = {2601.01234},\n"
            "  archivePrefix = {arXiv},\n"
            "  url = {https://arxiv.org/abs/2601.01234}\n"
            "}\n",
            encoding="utf-8",
        )

    def run_build(self, *arguments: str, success: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, "-B", str(self.project / "build.py"), *arguments],
            cwd=self.unrelated_cwd,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            timeout=30,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def read_html(self, relative_path: str) -> str:
        return (self.output / relative_path).read_text(encoding="utf-8")

    def replace_news(self, before: str, after: str) -> None:
        text = self.news_path.read_text(encoding="utf-8")
        self.assertIn(before, text)
        self.news_path.write_text(text.replace(before, after, 1), encoding="utf-8")

    @staticmethod
    def snapshot(directory: Path) -> dict[str, str]:
        return {
            str(path.relative_to(directory)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in directory.rglob("*")
            if path.is_file()
        }

    def test_build_from_unrelated_directory_generates_the_complete_site(self) -> None:
        self.run_build()
        expected_pages = (
            "index.html",
            "research/index.html",
            "projects/index.html",
            "contact/index.html",
            "members/index.html",
            "publications/index.html",
            "news/index.html",
            "news/research-announcement/index.html",
            "news/tags/algorithms/index.html",
            "404.html",
        )
        for relative_path in expected_pages:
            with self.subTest(page=relative_path):
                self.assertTrue((self.output / relative_path).is_file())
        self.assertIn("A research announcement", self.read_html("news/index.html"))
        self.assertIn("Jane Doe", self.read_html("members/index.html"))

    def test_pages_load_only_local_resources(self) -> None:
        self.run_build()
        resources = []
        for path in self.output.rglob("*.html"):
            parser = HTMLReferences()
            parser.feed(path.read_text(encoding="utf-8"))
            resources.extend(parser.resources)
            for resource in parser.resources:
                with self.subTest(page=path.name, resource=resource):
                    parsed = urlsplit(resource)
                    self.assertFalse(parsed.netloc, "A resource depends on an external host")
                    self.assertNotIn(parsed.scheme, {"http", "https"})
        self.assertTrue(resources, "The fixture should exercise actual local assets")

    def test_drafts_are_excluded_until_explicitly_requested(self) -> None:
        self.run_build()
        draft = self.output / "news/unpublished-announcement/index.html"
        self.assertFalse(draft.exists())
        self.assertNotIn("An unpublished announcement", self.read_html("news/index.html"))
        self.run_build("--include-drafts")
        self.assertTrue(draft.is_file())
        self.assertIn("An unpublished announcement", self.read_html("news/index.html"))

    def test_base_path_is_applied_to_every_internal_link_and_resource(self) -> None:
        self.run_build("--base-path", "/group/")
        for path in self.output.rglob("*.html"):
            parser = HTMLReferences()
            parser.feed(path.read_text(encoding="utf-8"))
            for reference in parser.links + parser.resources:
                parsed = urlsplit(reference)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                with self.subTest(page=str(path.relative_to(self.output)), reference=reference):
                    self.assertTrue(parsed.path.startswith("/group/"), reference)
                    target = self.output / unquote(parsed.path.removeprefix("/group/"))
                    self.assertTrue(target.is_file() or (target / "index.html").is_file(), reference)
        self.assertIn("/group/research/", self.read_html("news/research-announcement/index.html"))

    def test_check_mode_validates_without_creating_output(self) -> None:
        self.assertFalse(self.output.exists())
        self.run_build("--check")
        self.assertFalse(self.output.exists())

    def test_site_url_override_sets_canonical_urls_without_changing_config(self) -> None:
        source = (self.project / "site.toml").read_bytes()
        self.run_build("--site-url", "https://example.github.io/", "--base-path", "/group/")
        self.assertIn('rel="canonical" href="https://example.github.io/group/"', self.read_html("index.html"))
        self.assertIn(
            'rel="canonical" href="https://example.github.io/group/research/"',
            self.read_html("research/index.html"),
        )
        self.assertEqual((self.project / "site.toml").read_bytes(), source)

    def test_site_url_override_rejects_a_path_in_the_origin(self) -> None:
        result = self.run_build("--site-url", "https://example.github.io/group/", success=False)
        self.assertIn("base_path", result.stderr)
        self.assertFalse(self.output.exists())

    def test_output_option_places_files_in_the_requested_directory(self) -> None:
        destination = self.workspace / "custom-output"
        destination.mkdir()
        self.run_build("--output", str(destination))
        self.assertTrue((destination / "index.html").is_file())
        self.assertFalse(self.output.exists())

    def test_output_cannot_replace_or_write_inside_source_directories(self) -> None:
        before = self.snapshot(self.project)
        protected_outputs = (
            self.workspace,
            self.project,
            self.content,
            self.content / "preview",
            self.project / "static",
            self.project / "templates",
            self.project / "generator",
            self.project / "old",
            self.project / ".git",
        )
        for destination in protected_outputs:
            with self.subTest(destination=destination):
                self.run_build("--output", str(destination), success=False)
                self.assertEqual(self.snapshot(self.project), before)

    def test_output_cannot_replace_an_unrelated_nonempty_directory(self) -> None:
        destination = self.workspace / "personal-files"
        destination.mkdir()
        (destination / "notes.txt").write_text("Keep this file.\n", encoding="utf-8")
        before = self.snapshot(destination)
        self.run_build("--output", str(destination), success=False)
        self.assertEqual(self.snapshot(destination), before)

    def test_a_generated_custom_output_can_be_rebuilt(self) -> None:
        destination = self.workspace / "custom-output"
        self.run_build("--output", str(destination))
        self.replace_news("A concise announcement.", "A revised announcement.")
        self.run_build("--output", str(destination))
        html = (destination / "news/index.html").read_text(encoding="utf-8")
        self.assertIn("A revised announcement.", html)

    def test_quoted_iso_date_is_normalized_and_formatted(self) -> None:
        self.replace_news("date: 2025-05-01", 'date: "2025-05-01"')
        self.run_build()
        self.assertIn("May 1, 2025", self.read_html("news/research-announcement/index.html"))

    def test_metadata_is_escaped_in_text_and_html_attributes(self) -> None:
        title = 'A <script>bad()</script> & "quoted" announcement'
        summary = 'A "quoted" & <b>descriptive</b> summary.'
        self.replace_news("title: A research announcement", "title: " + json.dumps(title))
        self.replace_news("summary: A concise announcement.", "summary: " + json.dumps(summary))
        self.run_build()
        html = self.read_html("news/research-announcement/index.html")
        self.assertIn("&lt;script&gt;bad()&lt;/script&gt; &amp;", html)
        self.assertNotIn("<script>bad()</script>", html)

        class Metadata(HTMLParser):
            def __init__(self):
                super().__init__()
                self.descriptions: list[str] = []
                self.inline_scripts: list[dict] = []

            def handle_starttag(self, tag, attrs):
                attributes = dict(attrs)
                if tag == "meta" and attributes.get("name") == "description":
                    self.descriptions.append(attributes.get("content", ""))
                if tag == "script" and not attributes.get("src"):
                    self.inline_scripts.append(attributes)

        parsed = Metadata()
        parsed.feed(html)
        self.assertEqual(parsed.descriptions, [summary])
        self.assertEqual(parsed.inline_scripts, [])

    def test_markdown_links_to_local_and_cross_page_anchors_resolve(self) -> None:
        with (self.content / "pages" / "contact.md").open("a", encoding="utf-8") as handle:
            handle.write(
                "\n## Visiting {#visit}\n\n"
                "[Visit this section](#visit).\n\n"
                "[Streaming research](/research/#streaming-and-sketching).\n"
            )
        self.run_build("--base-path", "/group/")
        html = self.read_html("contact/index.html")
        parser = HTMLReferences()
        parser.feed(html)
        self.assertIn("#visit", parser.links)
        self.assertIn("/group/research/#streaming-and-sketching", parser.links)

    def test_markdown_link_to_a_missing_anchor_is_rejected(self) -> None:
        with (self.content / "pages" / "contact.md").open("a", encoding="utf-8") as handle:
            handle.write("\n[Missing section](/research/#not-a-section)\n")
        result = self.run_build(success=False)
        self.assertIn("not-a-section", result.stdout + result.stderr)
        self.assertIn("missing anchor", result.stdout + result.stderr)

    def test_case_variants_of_one_tag_do_not_duplicate_articles(self) -> None:
        self.replace_news("tags: [algorithms]", "tags: [algorithms, Algorithms]")
        self.run_build()
        parser = HTMLReferences()
        parser.feed(self.read_html("news/tags/algorithms/index.html"))
        self.assertEqual(parser.links.count("/news/research-announcement/"), 1)
        article = HTMLReferences()
        article.feed(self.read_html("news/research-announcement/index.html"))
        self.assertEqual(article.links.count("/news/tags/algorithms/"), 1)

    def test_invalid_site_url_type_has_an_actionable_diagnostic(self) -> None:
        path = self.project / "site.toml"
        text, replacements = re.subn(
            r'^url\s*=\s*"[^"\n]*"\s*$',
            "url = 123",
            path.read_text(encoding="utf-8"),
            count=1,
            flags=re.MULTILINE,
        )
        self.assertEqual(replacements, 1)
        path.write_text(text, encoding="utf-8")
        result = self.run_build("--check", success=False)
        diagnostic = result.stdout + result.stderr
        self.assertIn("site.toml", diagnostic)
        self.assertIn("url", diagnostic)
        self.assertNotIn("Traceback", diagnostic)

    def test_invalid_navigation_collection_has_an_actionable_diagnostic(self) -> None:
        path = self.project / "site.toml"
        text = re.sub(
            r"^\[\[navigation\]\]\n.*?(?=^\[|\Z)",
            "",
            path.read_text(encoding="utf-8"),
            flags=re.MULTILINE | re.DOTALL,
        )
        path.write_text('navigation = "not a collection"\n' + text, encoding="utf-8")
        result = self.run_build("--check", success=False)
        diagnostic = result.stdout + result.stderr
        self.assertIn("site.toml", diagnostic)
        self.assertIn("navigation", diagnostic)
        self.assertNotIn("Traceback", diagnostic)

    def test_missing_css_asset_is_rejected(self) -> None:
        with (self.project / "static/css/style.css").open("a", encoding="utf-8") as handle:
            handle.write('\n.fixture { background-image: url("../img/not-present.svg"); }\n')
        result = self.run_build("--check", success=False)
        self.assertIn("not-present.svg", result.stdout + result.stderr)

    def test_css_relative_asset_resolves_under_a_base_path(self) -> None:
        with (self.project / "static/css/style.css").open("a", encoding="utf-8") as handle:
            handle.write('\n.fixture { background-image: url("../img/logo-small.png"); }\n')
        self.run_build("--check", "--base-path", "/group/")

    def test_external_srcset_resource_is_rejected(self) -> None:
        with (self.content / "pages" / "contact.md").open("a", encoding="utf-8") as handle:
            handle.write(
                '\n<img src="/static/img/logo-small.png" '
                'srcset="/static/img/logo-small.png 1x, https://example.org/logo.png 2x" '
                'alt="Fixture">\n'
            )
        result = self.run_build("--check", success=False)
        self.assertIn("example.org/logo.png", result.stdout + result.stderr)

    def test_news_requires_a_title(self) -> None:
        self.replace_news("title: A research announcement\n", "")
        result = self.run_build(success=False)
        self.assertIn("announcement.md", result.stdout + result.stderr)

    def test_news_requires_a_date(self) -> None:
        self.replace_news("date: 2025-05-01\n", "")
        result = self.run_build(success=False)
        self.assertIn("announcement.md", result.stdout + result.stderr)

    def test_invalid_calendar_date_is_rejected(self) -> None:
        self.replace_news("date: 2025-05-01", 'date: "2025-02-30"')
        result = self.run_build(success=False)
        self.assertIn("announcement.md", result.stdout + result.stderr)

    def test_duplicate_news_slugs_are_rejected(self) -> None:
        (self.content / "news" / "duplicate.md").write_text(
            self.news_path.read_text(encoding="utf-8"), encoding="utf-8"
        )
        result = self.run_build(success=False)
        self.assertIn("research-announcement", result.stdout + result.stderr)

    def test_missing_member_photo_is_rejected(self) -> None:
        members = json.loads(self.members_path.read_text(encoding="utf-8"))
        members[0]["photo"] = "img/members/not-present.jpg"
        self.members_path.write_text(json.dumps(members), encoding="utf-8")
        result = self.run_build(success=False)
        self.assertIn("not-present.jpg", result.stdout + result.stderr)

    def test_broken_content_link_is_rejected(self) -> None:
        with (self.content / "pages" / "contact.md").open("a", encoding="utf-8") as handle:
            handle.write("\n[Missing destination](/not-a-page/)\n")
        result = self.run_build(success=False)
        self.assertIn("not-a-page", result.stdout + result.stderr)

    def test_failed_build_preserves_the_previous_valid_output(self) -> None:
        self.run_build()
        before = self.snapshot(self.output)
        self.replace_news("date: 2025-05-01", 'date: "not a date"')
        self.run_build(success=False)
        self.assertEqual(self.snapshot(self.output), before)

    def test_check_mode_preserves_existing_output(self) -> None:
        self.run_build()
        before = self.snapshot(self.output)
        self.replace_news("A concise announcement.", "An updated summary.")
        self.run_build("--check")
        self.assertEqual(self.snapshot(self.output), before)

    def test_publications_keep_conference_venue_and_preprint_links(self) -> None:
        self.run_build()
        html = self.read_html("publications/index.html")
        parser = HTMLReferences()
        parser.feed(html)
        self.assertIn("A Research Conference", html)
        self.assertIn("https://arxiv.org/abs/2601.01234", parser.links)
        self.assertIn("https://doi.org/10.1234/fixture", parser.links)
        self.assertLess(html.index("A streaming preprint"), html.index("A dynamic graph result"))


if __name__ == "__main__":
    unittest.main()
