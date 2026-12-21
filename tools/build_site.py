"""Build Edugame Hub's home page (site/) for GitHub Pages, into _site/ (or the folder given).

    python tools/build_site.py -o _site

The page in site/ is copied as it is. When a GoatCounter code is set (--goatcounter, or the
GOATCOUNTER_CODE variable that the Pages workflow passes from the organization's variable), visits
are counted with GoatCounter, which uses no cookies, and the footer links to the public visit numbers
for this site's pages. This is only for the published site: never the plugin, the standalone server,
or the games.

Standard library only.
"""
import argparse
import os
import re
import shutil
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
# The site's address under the organization's Pages domain (faya.togetherings.org/edugame-hub/).
SITE_PATH = "/edugame-hub/"
MARKER = "<!-- visit numbers -->"
GOATCOUNTER_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,49}$")


class SiteError(Exception):
    pass


def goatcounter_code(given):
    """The GoatCounter code to use, or None for no counting."""
    code = (given or "").strip().lower()
    if not code:
        return None
    if not GOATCOUNTER_RE.match(code):
        raise SiteError("A GoatCounter code is the part before .goatcounter.com, like 'togetherings'.")
    return code


def tracker(code):
    return ('<!-- Visits are counted with GoatCounter (no cookies). -->\n'
            '<script data-goatcounter="https://%s.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>\n'
            % code)


def visits_url(code, path=SITE_PATH):
    """The public visit numbers, filtered to this site's own pages."""
    return "https://%s.goatcounter.com/?filter=%s" % (code, urllib.parse.quote(path, safe=""))


def add_counting(html, code):
    """The page with GoatCounter's script before </head> and the footer's link at the marker."""
    if "</head>" not in html or MARKER not in html:
        raise SiteError("site/index.html needs a </head> and the marker %s in its footer." % MARKER)
    html = html.replace("</head>", tracker(code) + "</head>", 1)
    return html.replace(MARKER, '<a href="%s">Visit numbers</a>.' % visits_url(code), 1)


def build(out_dir, goatcounter=None):
    code = goatcounter_code(goatcounter)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    shutil.copytree(SITE, out_dir)
    if code:
        page = os.path.join(out_dir, "index.html")
        with open(page, encoding="utf-8") as f:
            html = f.read()
        with open(page, "w", encoding="utf-8") as f:
            f.write(add_counting(html, code))
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build Edugame Hub's home page for GitHub Pages.")
    parser.add_argument("-o", "--out", default="_site", help="where to write the site (default _site)")
    parser.add_argument("--goatcounter", default=os.environ.get("GOATCOUNTER_CODE") or None,
                        help="count visits with this GoatCounter code (or set GOATCOUNTER_CODE)")
    args = parser.parse_args(argv)
    try:
        code = build(args.out, args.goatcounter)
    except SiteError as e:
        sys.exit("Couldn't build the site: %s" % e)
    print("Wrote %s%s." % (args.out, " (counted with GoatCounter: %s)" % code if code else ""))


if __name__ == "__main__":
    main()
