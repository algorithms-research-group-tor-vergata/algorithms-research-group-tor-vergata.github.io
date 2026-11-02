# ARGV website

A small, file-based static site generator for the Algorithm Research Group at the University of Rome Tor Vergata. Python reads Markdown, JSON and BibTeX, then Jinja renders ordinary HTML. Stylesheets, scripts and images are served locally. Typography uses system fonts; the site needs no browser-side framework or CDN.

## Quick start

Use Python 3.11 or newer. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
python -m http.server --bind 127.0.0.1 --directory dist 8000
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). After editing a source file, run `python build.py` again and refresh the browser. The preview server serves the generated files directly; it does not rebuild them.

The four direct build dependencies are Jinja2, Markdown, pybtex and python-frontmatter. Flask, Node.js and a CSS compilation step are not required.

## Build commands

```bash
python build.py                         # Generate dist/
python build.py --check                 # Validate a temporary build; leave output untouched
python build.py --output preview        # Generate preview/ instead of dist/
python build.py --base-path /group/     # Build for a host mounted at /group/
python build.py --site-url https://example.org  # Override the canonical origin
python build.py --include-drafts        # Include draft news explicitly
```

Project paths are resolved relative to `build.py`, so the build can also run from another working directory. Relative `--output` paths are resolved from the project root; absolute output paths are supported.

`--base-path` changes internal links and asset URLs. The host must mount the generated output at that prefix. The preview command above serves the output at `/`; use an empty base path for that preview.

`--site-url` overrides the public origin used in canonical links without changing `site.toml`. Supply only the scheme and hostname, and use `--base-path` for any path below that origin.

A successful build replaces the output directory after generation and validation. A failed build leaves the previous output intact. Generated output is disposable: edit source files, then rebuild.

For a custom `--output`, choose a new or empty directory, or a previous generator output containing its `.argv-build` marker. Source directories and unrelated non-empty directories are protected from replacement.

## Source layout

```text
build.py                  Command-line entry point
site.toml                 Site settings, navigation, member groups and research topics
generator/
    content.py            Content loading, validation and normalization
    pages.py              Page URLs, templates and contexts
    render.py             Jinja environment and rendering
    build.py              Output generation and checks
content/
    pages/                Markdown pages
    news/                 Markdown news items
    members.json          People and group membership
    publications.bib      Bibliography
static/
    css/                  Stylesheets
    js/                   Navigation enhancement
    img/                  Logos and member photos
templates/                Jinja HTML templates
tests/                    Generator tests
dist/                     Generated site; ignored by Git
old/                      Original sketch and content snapshot; ignored by Git
```

Content and images are source files and belong in Git. `old/` preserves the previous implementation for reference and is never read by the new generator.

## Site configuration

Edit `site.toml` to change the site's identity and navigation:

- `[site]` contains the name, description, affiliation, location, canonical `url` and `base_path`.
- `[[navigation]]` entries require `label`, `url` and a section name such as `section = "research"`.
- `[[member_groups]]` entries define group IDs, display labels and order.
- `[[research_topics]]` entries define the home page's topic titles, descriptions and research-page links.

Keep topic link fragments in sync with heading IDs in `content/pages/research.md`. Set the canonical `url` to the final public domain when hosting the site.

## Editing pages

Add a Markdown file under `content/pages/`. Its filename becomes the page URL: `research.md` produces `/research/`, while `index.md` produces `/`.

```markdown
---
title: Research
description: A short description used in page metadata.
intro: An optional introduction below the page title.
---

## A research topic {#topic}

Write the page content here. Link to our [publications](/publications/).
```

Templates provide the page's H1. Start body headings at H2. Standard Markdown, tables, fenced code blocks and explicit heading IDs such as `{#topic}` are supported. Markdown and any embedded HTML are trusted repository content.

Write internal links from the site root with a trailing slash, such as `/members/` or `/research/#topic`. Use Markdown link and image syntax for local resources so the generator applies the configured base path. Use full `https://` URLs for external links.

The home template uses the introduction in `content/pages/index.md` and presents research topics, recent publications and news. Optional `headline` and `eyebrow` metadata control its opening text. Projects intentionally remains a short work-in-progress page; its `status: work-in-progress` metadata selects that presentation.

## Adding news

Create a Markdown file under `content/news/` with a readable filename and stable slug:

```markdown
---
title: A new research update
date: 2026-10-31
slug: a-new-research-update
summary: A concise, plain-text introduction shown in news lists.
tags: [group news]
author: ARGV
draft: true
---

Write the full announcement here.
```

`title` and `date` are required. Set a stable `slug` explicitly; if omitted, the filename is used. `author` is optional. Use an ISO date, a unique lowercase slug with hyphens and a YAML boolean for `draft`. Set `draft: false` to publish. Drafts are excluded unless the build uses `--include-drafts`; they are also excluded from ordinary lists and tag pages.

The date in front matter is authoritative. Published items are ordered newest first, and their tags generate archive pages. An explicit plain-text `summary` is recommended; otherwise the generator extracts a short text introduction. Previews never cut through generated HTML.

## Editing members

`content/members.json` is an ordered list. Each person has a stable `id`, a name, a role, a configured group and a short plain-text biography:

```json
{
  "id": "name-surname",
  "name": "Name Surname",
  "role": "PhD Student",
  "group": "phd",
  "bio": "A concise description of research interests."
}
```

Optional fields are `email`, `website` and `photo`. Omit unknown values. Photo paths are relative to `static/`, for example `img/members/name_surname.jpg`. Profiles without a photo use an initials placeholder. Member groups and their display order are configured in `site.toml`.

## Editing publications

Add or update entries in `content/publications.bib`. The generator orders them by year and reads venues from `journal` or `booktitle`. Links use `doi`, `url`, arXiv `eprint` with `archivePrefix = {arXiv}`, and optional `code_url` (`code` is also accepted). Each entry includes its BibTeX in a native HTML disclosure element.

Keep titles, author names and other bibliographic information in the BibTeX source. Available source links are retained when an entry has no DOI.

## Styling and behavior

Edit `templates/` for structure, `static/css/` for appearance and `static/js/` for the mobile navigation enhancement. Markdown typography is styled with scoped CSS. The generated HTML is not reparsed to inject styling classes.

Use the template helpers `url('/research/')` and `static_url('css/style.css')` for local paths. These helpers apply the configured base path. Page metadata, navigation and content contexts are shared by the same generation pipeline.

## Validation and tests

The build checks required content fields, dates, unique slugs and IDs, referenced images, generated routes and internal links. It reports source errors instead of silently producing incomplete pages. External links are not fetched during validation.

Run the tests with:

```bash
python -m unittest discover -s tests -v
```

## Preview and hosting

Publish the contents of `dist/` to a static file host. No Python process is needed in production.

### GitHub Pages

The repository includes `.github/workflows/pages.yml`. Once enabled, this workflow builds and deploys the site after pushes to `main`; it can also be started manually from the Actions tab. It uses only GitHub's official actions, installs the Python build dependencies, runs the generator tests, and uploads only `dist/` to Pages. Generated files stay out of Git, and `old/` is never published.

To activate it:

1. Commit and push the workflow and generator changes to the repository.
2. In the repository's **Settings → Pages → Build and deployment**, set **Source** to **GitHub Actions**.
3. In **Actions → Deploy GitHub Pages**, choose **Run workflow** on `main`. Subsequent pushes to `main` rebuild and publish automatically.

For the current repository, the default public address is `https://alessandrostr95.github.io/ARGV-website/`. The workflow obtains the origin and base path from GitHub Pages, so CSS, images, navigation and canonical links use the correct deployment address without changing the local preview settings. If a custom domain is configured later, the same workflow uses that address.

GitHub Free supports Pages in public repositories. Publishing from a private repository requires a supported paid plan. A private source repository does not by itself make the published site private. See the [GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) and [publishing-source configuration](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

The workflow has been prepared locally; enabling Pages and pushing these changes are separate steps.

### Error page

The build generates `404.html`. Preview it at [http://127.0.0.1:8000/404.html](http://127.0.0.1:8000/404.html). A production host must be configured to use that file for missing routes. Python's standard `http.server` uses its own response for unknown URLs and does not automatically serve the custom 404 page.
