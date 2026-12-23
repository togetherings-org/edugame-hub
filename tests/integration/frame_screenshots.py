"""
Screenshots of the games page in a running Kolibri, inside Kolibri's own page frame: signed in as a learner and as
an administrator, at a computer's width and a phone's, with Kolibri's side menu open, and Kolibri's Learn page to
compare with. Also the side menu with a few of Kolibri's icons in place of the menu entry's star, to choose from.

    python -m tests.integration.frame_screenshots http://127.0.0.1:8080/ OUT_DIR

Accounts: admin / admin123 and learner / learner123. Runs best after tests/integration/smoke.py, which leaves
results and classes to show. Exits non-zero if a page shows an error or isn't inside Kolibri's frame.
"""
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright

SIZES = {"computer": {"width": 1280, "height": 900}, "phone": {"width": 390, "height": 844}}
USERS = {"learner": ("learner", "learner123"), "admin": ("admin", "admin123")}
MM, NH = "g-org.togetherings.memory-match", "g-org.togetherings.number-hunt"
PAGES = {
    "learner": [("games", "#/games"), ("scoreboard", "#/board/" + NH)],
    "admin": [
        ("games", "#/games"),
        ("scoreboard", "#/board/" + NH),
        ("challenges", "#/challenges/" + MM),
        ("results", "#/results/" + NH),
        ("settings", "#/settings/" + MM),
        ("setup", "#/setup"),
    ],
}
# Kolibri's own icons that come closest to a joystick (Kolibri has no game icon, and plugins can't add one).
ICONS = ["star", "app", "html5", "interactSolid", "practiceSolid", "activities"]


def sign_in(page, base, username, password):
    # Through Kolibri's own session API, as its sign-in page does.
    page.goto(base + "en/auth/")
    facility = page.request.get(base + "api/public/v1/facility/").json()[0]["id"]
    page.request.get(base + "api/auth/session/current/")            # sets Kolibri's CSRF cookie
    r = page.request.post(
        base + "api/auth/session/",
        data={"username": username, "password": password, "facility": facility},
        headers={"X-CSRFToken": csrf(page), "Referer": base + "en/auth/"},
    )
    if not r.ok:
        raise SystemExit("couldn't sign in as %s: %s %s" % (username, r.status, r.text()[:200]))


def csrf(page):
    return [c["value"] for c in page.context.cookies() if c["name"].endswith("csrftoken")][0]


def make_challenge(page, base):
    """A challenge to show on the Challenges page, for the first class (smoke.py makes classes)."""
    classes = page.request.get(base + "en/edugame_hub/api/classes").json().get("classes", [])
    if not classes:
        return
    r = page.request.post(
        base + "en/edugame_hub/api/games/%s/challenges" % MM,
        data={"title": "Pairs race", "class_id": classes[0]["id"], "counts": "best", "settings": {"pairs": 6}},
        headers={"X-CSRFToken": csrf(page), "Referer": base + "en/edugame_hub/"},
    )
    print("challenge for the screenshots: %s" % r.status, flush=True)


def open_page(page, base, hash_):
    page.goto(base + "en/edugame_hub/" + hash_)
    page.locator("#view > *").first.wait_for(timeout=60000)
    page.wait_for_timeout(2000)                      # Kolibri's app bar, tabs and fonts settle


def open_menu(page):
    toggle = page.get_by_role("button", name=re.compile("menu|navigation", re.I)).locator("visible=true").first
    try:
        toggle.click(timeout=10000)
    except Exception:                                # phone widths: click the button directly
        page.evaluate("""() => [...document.querySelectorAll('button')]
            .find(b => /menu|navigation/i.test(b.getAttribute('aria-label') || '')).click()""")
    page.wait_for_timeout(1200)


def swapper(icon):
    """For page.route: the games page as Kolibri sends it, with another icon in the menu entry's data."""
    def swap(route, request=None):
        response = route.fetch()
        text = response.text()
        body = text.replace('"label":"Games"}', '"label":"Games","icon":%s}' % json.dumps(icon))
        print("  menu icon %s: %s" % (icon, "swapped" if body != text else "menu data not found"), flush=True)
        route.fulfill(response=response, body=body)
    return swap


def main(base, out):
    os.makedirs(out, exist_ok=True)
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for who, (username, password) in USERS.items():
            for size_name, size in SIZES.items():
                context = browser.new_context(viewport=size)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                sign_in(page, base, username, password)
                if who == "admin" and size_name == "computer":
                    make_challenge(page, base)
                for name, hash_ in PAGES[who]:
                    open_page(page, base, hash_)
                    shot = "%s-%s-%s.png" % (name, who, size_name)
                    page.screenshot(path=os.path.join(out, shot), full_page=True)
                    framed = page.evaluate("() => document.documentElement.classList.contains('in-kolibri')")
                    tabs = page.evaluate("""() => [...document.querySelectorAll('a.tab')]
                        .filter(a => a.offsetParent).map(a => a.textContent.trim())""")
                    print("%s  tabs shown: %s" % (shot, tabs), flush=True)
                    if not framed:
                        problems.append("%s: not inside Kolibri's frame" % shot)
                    if page.locator("#view .empty h2:has-text('Something went wrong')").count():
                        problems.append("%s: the page shows an error" % shot)
                # Kolibri's side menu, opened from its app bar
                open_page(page, base, "#/games")
                open_menu(page)
                menu = "menu-%s-%s.png" % (who, size_name)
                page.screenshot(path=os.path.join(out, menu))
                print(menu, flush=True)
                # On a phone, the tabs that don't fit go in Kolibri's "More" menu
                if size_name == "phone" and who == "admin":
                    page.reload()                            # closes the side menu
                    page.locator("#view > *").first.wait_for(timeout=60000)
                    page.wait_for_timeout(2000)
                    more = page.get_by_role("button", name=re.compile("more", re.I)).locator("visible=true")
                    if more.count():
                        try:
                            more.first.click(timeout=5000)
                        except Exception:                   # something lies over it: click it directly
                            more.first.evaluate("b => b.click()")
                        page.wait_for_timeout(800)
                        page.screenshot(path=os.path.join(out, "tabs-more-admin-phone.png"))
                        print("tabs-more-admin-phone.png", flush=True)
                    else:
                        print("no 'More' button on the phone", flush=True)
                if who == "learner":
                    page.goto(base + "en/learn/#/home")
                    page.wait_for_timeout(5000)
                    welcome = page.get_by_role("button", name=re.compile("continue", re.I))
                    if welcome.count():                      # Kolibri's first-visit welcome dialog
                        welcome.first.click()
                        page.wait_for_timeout(1000)
                    page.screenshot(path=os.path.join(out, "kolibri-learn-%s.png" % size_name), full_page=True)
                for e in errors:
                    print("  browser error: %s" % e[:300], flush=True)
                context.close()

        # The side menu with other icons for "Games": the page as Kolibri sends it, with another icon named in
        # the menu entry's data (static/edugame_hub.side_nav/side_nav.js reads "icon" from it).
        context = browser.new_context(viewport=SIZES["computer"])
        page = context.new_page()
        sign_in(page, base, "learner", "learner123")
        page_url = lambda url: url.split("#")[0].split("?")[0].endswith("/en/edugame_hub/")  # noqa: E731
        for icon in ICONS:
            page.route(page_url, swapper(icon))
            page.goto("about:blank")                         # so the games page loads afresh
            open_page(page, base, "#/games")
            open_menu(page)
            page.screenshot(path=os.path.join(out, "menu-icon-%s.png" % icon), clip={"x": 0, "y": 0, "width": 300, "height": 330})
            print("menu-icon-%s.png" % icon, flush=True)
            page.unroute(page_url)
        context.close()
        browser.close()
    if problems:
        print("\n".join(problems))
        sys.exit(1)


if __name__ == "__main__":
    main(*sys.argv[1:3])
