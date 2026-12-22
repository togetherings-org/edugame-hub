"""Build Edugame Hub's home page (site/) for GitHub Pages, into _site/ (or the folder given).

    python tools/build_site.py -o _site

The page in site/ is copied as it is. When a GoatCounter code is set (--goatcounter, or the
GOATCOUNTER_CODE variable that the Pages workflow passes from the organization's variable), visits
are counted with GoatCounter, which uses no cookies, and the footer shows "Views for this page: 1,234 ·
stats by GoatCounter" from GoatCounter's public counter, linking to this page on the dashboard (hidden
until the count loads). This is only for the published site: never the plugin, the standalone server,
or the games.

Standard library only.
"""
import argparse
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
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


def views(code):
    """The footer's line with this page's views, filled in and shown by VIEWS_SCRIPT once GoatCounter answers."""
    return ('<span id="gc-views" style="display:none">Views for this page: <span class="gc-views-n"></span> &middot; '
            '<a href="https://%s.goatcounter.com/">stats by GoatCounter</a></span>' % code)


VIEWS_SCRIPT = """<script>
  // Shows this page's views from GoatCounter's public counter, with a link to this page on the dashboard.
  // Stays hidden if the counter can't be read (no script, an ad blocker, or a page with no views yet).
  (function () {
    var box = document.getElementById("gc-views"), tries = 0;
    if (!box || !window.XMLHttpRequest) return;
    function show() {
      var gc = window.goatcounter, tag = document.querySelector("script[data-goatcounter]");
      if (!gc || !gc.get_data || !tag) {
        if (++tries < 50) setTimeout(show, 200);
        return;
      }
      var base = tag.getAttribute("data-goatcounter").replace(/count$/, ""), path = gc.get_data().p;
      var x = new XMLHttpRequest();
      x.open("GET", base + "counter/" + encodeURIComponent(path) + ".json");
      x.onload = function () {
        var n;
        try { n = String(JSON.parse(x.responseText).count).replace(/[^0-9]/g, ""); } catch (e) { return; }
        if (x.status !== 200 || !n) return;
        var lang = document.documentElement.lang || "en";
        box.querySelector(".gc-views-n").textContent = Number(n).toLocaleString(lang);
        box.querySelector("a").href = base + "?filter=" + encodeURIComponent("at:start at:end in:path " + path);
        box.style.display = "";
      };
      x.send();
    }
    show();
  })();
</script>
"""


def add_counting(html, code):
    """The page with GoatCounter's script before </head>, the views line at the marker, and its script
    before </body>."""
    if "</head>" not in html or "</body>" not in html or MARKER not in html:
        raise SiteError("site/index.html needs a </head>, a </body>, and the marker %s in its footer." % MARKER)
    html = html.replace("</head>", tracker(code) + "</head>", 1)
    html = html.replace(MARKER, views(code), 1)
    return html.replace("</body>", VIEWS_SCRIPT + "</body>", 1)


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
