"""Declare every generated page in one place."""

from dataclasses import dataclass, field

from .content import ContentError


@dataclass
class Page:
    url: str
    template: str
    title: str
    description: str = ""
    html: str = ""
    metadata: dict = field(default_factory=dict)
    active_section: str = ""
    context: dict = field(default_factory=dict)
    source: str = "generated page"

    @property
    def output_path(self) -> str:
        return "404.html" if self.url == "/404.html" else self.url.lstrip("/") + "index.html"


def make_pages(content: dict) -> list[Page]:
    pages = []
    for item in content["pages"]:
        pages.append(Page(
            **item, template="home.html" if item["url"] == "/" else "page.html",
            active_section="home" if item["url"] == "/" else item["url"].strip("/").split("/")[0],
        ))
    pages.extend([
        Page("/members/", "members.html", "People", "Meet the researchers in the Algorithm Research Group.", active_section="members"),
        Page("/publications/", "publications.html", "Publications", "Research papers, preprints and bibliographic references from ARGV.", active_section="publications"),
        Page("/news/", "news_index.html", "News", "Research updates and announcements from ARGV.", active_section="news"),
        Page("/404.html", "404.html", "Page not found", "The requested page could not be found."),
    ])
    tag_articles, tag_labels = {}, {}
    for article in content["news"]:
        pages.append(Page(
            article["url"], "news.html", article["title"], article["summary"], active_section="news",
            context={"article": article}, source=article["source"],
        ))
        for tag in article["tag_links"]:
            tag_articles.setdefault(tag["slug"], []).append(article)
            tag_labels[tag["slug"]] = tag["label"]
    for slug, articles in sorted(tag_articles.items()):
        label = tag_labels[slug]
        pages.append(Page(
            f"/news/tags/{slug}/", "tag.html", f"News tagged {label}", f"ARGV news tagged {label}.",
            active_section="news", context={"tag": label, "tag_news": articles},
        ))
    seen = {}
    for page in pages:
        if page.url in seen:
            raise ContentError(f"{page.source}: duplicate page URL '{page.url}' (also in {seen[page.url]})")
        seen[page.url] = page.source
    return pages


def shared_context(content: dict, config: dict) -> dict:
    groups = []
    for group in config["member_groups"]:
        members = [member for member in content["people"] if member["group"] == group["id"]]
        if members:
            groups.append({**group, "members": members})
    by_year = {}
    for publication in content["publications"]:
        by_year.setdefault(publication["year"], []).append(publication)
    return {
        "site": config["site"], "current_year": config["site"]["current_year"],
        "people": content["people"], "member_groups": groups,
        "news": content["news"], "publications": content["publications"],
        "recent_publications": content["publications"][:3],
        "grouped_publications": [{"year": year, "entries": entries} for year, entries in by_year.items()],
        "research_topics": config.get("research_topics", []),
    }
