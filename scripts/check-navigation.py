"""Read-only checks and shared navigation rules for the static CASHBRAIN site."""
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
HOME = Path("index.html")
PUBLIC_HOME = "https://learn4life-ua.github.io/cashbrain/"
PROJECT = "https://cashbrain.agrokoledg.poltava.ua/"
SECTIONS = {
    "academic-integrity": "Академічна доброчесність",
    "simulators": "Симулятори",
    "calculators": "Калькулятори",
    "tests": "Тести",
    "interactive-cases": "Інтерактивні кейси",
    "worksheets": "Робочі аркуші",
    "financial-investigations": "Фінансові розслідування",
    "pamiatky": "Пам’ятки",
    "checklists": "Чек-листи",
}

# Deliberately closed list. New pages must not inherit an exemption by location.
AUTONOMOUS = {
    Path("pamiatky/01-rozumnyi-biudzhet/index.html"),
    Path("pamiatky/02-finansova-podushka/index.html"),
    Path("pamiatky/03-finansova-tsil/index.html"),
    Path("pamiatky/04-impulsyvni-pokupky/index.html"),
    Path("pamiatky/05-bezpechna-oplata/index.html"),
    Path("pamiatky/06-dani-kartky-pid-zahrozoiu/index.html"),
    Path("pamiatky/07-kredyt-bez-pastky/index.html"),
    Path("pamiatky/08-persha-zarplata/index.html"),
    Path("pamiatky/09-bankivskyi-zastosunok/index.html"),
    Path("pamiatky/10-pidpysky/index.html"),
    Path("pamiatky/11-podatky-iz-zarplaty/index.html"),
    Path("pamiatky/12-bankivska-vypyska/index.html"),
    Path("checklists/01-biudzhet-pid-kontrolem/index.html"),
    Path("checklists/02-kudy-znykaiut-hroshi/index.html"),
    Path("checklists/03-moia-finansova-podushka/index.html"),
    Path("checklists/04-tsil-bez-pomylok/index.html"),
    Path("checklists/05-sait-bez-pastok/index.html"),
    Path("checklists/06-pidozrilyi-dzvinok/index.html"),
    Path("checklists/07-zastosunok-pid-kontrolem/index.html"),
    Path("checklists/08-pidpysky-bez-siurpryziv/index.html"),
    Path("checklists/09-zarplata-bez-zahadok/index.html"),
    Path("checklists/10-podatky-bez-pomylok/index.html"),
    Path("checklists/11-ideia-shcho-prynosyt-dokhid/index.html"),
    Path("checklists/12-skilky-koshtuie-moia-robota/index.html"),
    Path("checklists/13-bezpechna-persha-robota/index.html"),
    Path("checklists/14-reziume-pered-vidpravlenniam/index.html"),
}

SHORTCUTS = {
    HOME: ["#formats", "#how-it-works"],
    Path("financial-investigations/index.html"): ["#catalog", "#method"],
    **{Path(section, "index.html"): ["#catalog", "#guide"]
       for section in ("checklists", "pamiatky", "simulators", "worksheets")},
}
for material in (
    "interactive-cases/zastrakhuvaty-chy-ryzyknuty",
    "simulators/mii-finansovyi-hodynnyk",
    "simulators/mii-pershyi-minibiznes",
    "simulators/investytsiinyi-navihator",
    "simulators/mii-bankivskyi-vybir",
):
    SHORTCUTS[Path(material, "index.html")] = ["../"]


def prefix(path):
    return "../" * (len(path.parts) - 1) or "./"


def home_url(path):
    return PUBLIC_HOME if path == Path("academic-integrity/index.html") else prefix(path)


def menu_items(path):
    items = []
    for slug, label in SECTIONS.items():
        current = ' aria-current="page"' if path.parts[0] == slug else ""
        items.append(f'<li><a href="{prefix(path)}{slug}/"{current}>{label}</a></li>')
    return items


def breadcrumb_items(path, source):
    if path == HOME or path in AUTONOMOUS:
        return []
    section = path.parts[0]
    if section not in SECTIONS or path.name != "index.html" or len(path.parts) not in (2, 3):
        raise ValueError("unsupported route")
    items = [f'<li><a href="{home_url(path)}">Головна</a></li>']
    title = SECTIONS[section]
    if len(path.parts) == 3:
        items.append(f'<li><a href="../">{title}</a></li>')
    if len(path.parts) == 3 or section == "academic-integrity":
        heading = re.search(r"<h1\b[^>]*>(.*?)</h1>", source, re.S)
        title = " ".join(unescape(re.sub("<[^>]+>", " ", heading[1])).split()) if heading else ""
        if not title:
            raise ValueError("missing H1")
    return items + [f'<li><span aria-current="page">{escape(title)}</span></li>']


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = []
        self.ids = set()
        self.headers = []
        self.in_header = False
        self.crumbs = self.current = self.menus = 0
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "header" and a.get("class") in ("cb-header", "web-toolbar"):
            self.headers.append([])
            self.in_header = True
        if tag == "a" and "href" in a:
            href = a["href"] or ""
            self.links.append(href)
            if self.in_header:
                self.headers[-1].append(href)
        if tag == "details" and a.get("class") in ("cb-menu", "web-formats"):
            self.menus += 1
        if tag == "nav" and a.get("aria-label") == "Хлібні крихти":
            self.crumbs += 1
        if tag == "span" and a.get("aria-current") == "page":
            self.current += 1

    def handle_endtag(self, tag):
        if tag == "header":
            self.in_header = False


def check_layout(path, source, page):
    standalone = path in AUTONOMOUS
    kind = "web-formats" if standalone else "cb-menu"
    compact = re.sub(r">\s+<", "><", source)
    menu = (f'<details class="{kind}"><summary>Усі формати</summary><ul>'
            + "".join(menu_items(path)) + "</ul></details>")
    if page.menus != 1 or menu not in compact:
        yield "invalid menu (labels, order, URLs or current section)"
    routes = [prefix(path) + slug + "/" for slug in SECTIONS]
    if standalone:
        article = "memo" if path.parts[0] == "pamiatky" else "checklist"
        if f'<article class="{article}"' not in source or '<header class="web-toolbar">' not in source:
            yield "missing autonomous layout"
        expected = ["../", *routes]
    else:
        expected = [home_url(path), *routes, *SHORTCUTS.get(path, []), PROJECT]
        if f'<a class="cb-logo" href="{home_url(path)}"' not in source:
            yield "missing home logo link"
        if '<nav class="cb-global-nav" aria-label="Головна навігація">' not in source:
            yield "missing global navigation"
    if page.headers != [expected]:
        yield "incorrect header links"
    items = breadcrumb_items(path, source)
    required = int(bool(items))
    if (page.crumbs, page.current) != (required, required):
        yield "incorrect breadcrumb or current page count"
    if items:
        trail = ('<nav class="cb-shell-width" aria-label="Хлібні крихти"><ol>'
                 + "".join(items) + "</ol></nav>")
        if '<div class="cb-trail">' + trail + '</div>' not in compact:
            yield "incorrect breadcrumb path or label"


def check():
    pages = {}
    errors = []
    for file in sorted(ROOT.rglob("*.html")):
        path = file.relative_to(ROOT)
        source = file.read_text(encoding="utf-8")
        pages[path] = Page(source)
        try:
            for issue in check_layout(path, source, pages[path]):
                errors.append(f"{path}: {issue}")
        except ValueError as exc:
            errors.append(f"{path}: {exc}")

    for path in sorted(({HOME} | AUTONOMOUS) - pages.keys()):
        errors.append(f"{path}: missing page")
    graph = {path: set() for path in pages}
    count = 0
    for path, page in pages.items():
        for href in page.links:
            url = urlsplit(href)
            if url.scheme or url.netloc:
                continue
            count += 1
            target = ROOT / path
            if url.path:
                target = (target.parent / unquote(url.path)).resolve()
                if target.is_dir():
                    target /= "index.html"
            if not href or not target.is_relative_to(ROOT) or not target.is_file():
                errors.append(f"{path}: missing or invalid file {href!r}")
                continue
            dest = target.relative_to(ROOT)
            if dest in pages:
                graph[path].add(dest)
                if url.fragment and unquote(url.fragment) not in pages[dest].ids:
                    errors.append(f"{path}: missing anchor {href}")

    reachable = set()
    pending = [HOME] if HOME in pages else []
    while pending:
        path = pending.pop()
        if path not in reachable:
            reachable.add(path)
            pending.extend(graph[path] - reachable)
    for path in sorted(pages.keys() - reachable):
        errors.append(f"{path}: unreachable")
    print(f"pages={len(pages)} reachable={len(reachable)} internal_links={count} "
          f"autonomous={len(AUTONOMOUS & pages.keys())} errors={len(errors)}")
    for error in errors:
        print(error)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(check())
