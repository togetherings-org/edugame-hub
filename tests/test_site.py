"""The published home page (tools/build_site.py): visits are counted only when a GoatCounter code is set."""
import importlib.util
import os

import pytest

from tests.helpers import ROOT

spec = importlib.util.spec_from_file_location("build_site", os.path.join(ROOT, "tools", "build_site.py"))
build_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_site)


def built(tmp_path, code):
    out = str(tmp_path / "_site")
    build_site.build(out, code)
    with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
        return f.read()


def test_no_code_is_the_page_as_it_is(tmp_path):
    with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as f:
        assert built(tmp_path, None) == f.read()


def test_a_code_adds_the_script_and_the_views_line(tmp_path):
    page = built(tmp_path, " Togetherings ")
    assert ('<script data-goatcounter="https://togetherings.goatcounter.com/count" async '
            'src="//gc.zgo.at/count.js"></script>\n</head>') in page
    assert ('MIT licence. <span id="gc-views" style="display:none">Views for this page: <span class="gc-views-n"></span> '
            '&middot; <a href="https://togetherings.goatcounter.com/">stats by GoatCounter</a></span></footer>') in page
    assert 'base + "counter/" + encodeURIComponent(path) + ".json"' in page
    assert page.index('id="gc-views"') < page.index('getElementById("gc-views")') < page.index("</body>")
    assert build_site.MARKER not in page


@pytest.mark.parametrize("bad", ["a", "evil.com/x", "-x", 'x"><script>'])
def test_a_bad_code_is_refused(tmp_path, bad):
    with pytest.raises(build_site.SiteError):
        built(tmp_path, bad)


def test_the_page_has_the_marker():
    with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as f:
        assert f.read().count(build_site.MARKER) == 1


def test_counting_stays_out_of_the_plugin_and_the_games():
    for folder in ("edugame_hub", "games"):
        for dirpath, _, files in os.walk(os.path.join(ROOT, folder)):
            for name in files:
                if name.endswith((".py", ".js", ".html")):
                    with open(os.path.join(dirpath, name), encoding="utf-8", errors="replace") as f:
                        assert "goatcounter" not in f.read().lower(), os.path.join(dirpath, name)
