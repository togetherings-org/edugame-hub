"""
Screenshots of the games page in a running Kolibri, for the trial of Kolibri's own page frame (frame-trial.yml):
signed in as a learner and as an administrator, at a computer's width and a phone's, with Kolibri's side menu open,
and Kolibri's Learn page to compare with.

    python -m tests.integration.frame_screenshots http://127.0.0.1:8080/ OUT_DIR PREFIX

Accounts: admin / admin123 and learner / learner123 (made by the workflow). PREFIX names the files ("before",
"after"). Exits non-zero if the page shows an error, or if "after" doesn't show Kolibri's frame.
"""
import os
import re
import sys

from playwright.sync_api import sync_playwright

SIZES = {"computer": {"width": 1280, "height": 900}, "phone": {"width": 390, "height": 844}}
USERS = {"learner": ("learner", "learner123"), "admin": ("admin", "admin123")}


def sign_in(page, base, username, password, out):
    # Through Kolibri's own session API, as its sign-in page does. (Learners on this test device sign in with no
    # password, so the sign-in page's steps differ between accounts.)
    page.goto(base + "en/auth/")
    facility = page.request.get(base + "api/public/v1/facility/").json()[0]["id"]
    page.request.get(base + "api/auth/session/current/")            # sets Kolibri's CSRF cookie
    token = [c["value"] for c in page.context.cookies() if c["name"].endswith("csrftoken")][0]
    r = page.request.post(
        base + "api/auth/session/",
        data={"username": username, "password": password, "facility": facility},
        headers={"X-CSRFToken": token, "Referer": base + "en/auth/"},
    )
    if not r.ok:
        raise SystemExit("couldn't sign in as %s: %s %s" % (username, r.status, r.text()[:200]))


def games_page(page, base):
    page.goto(base + "en/edugame_hub/")
    page.locator("#view .page-head, #view .empty, #view .shelf").first.wait_for(timeout=60000)
    page.wait_for_timeout(1500)                      # Kolibri's app bar and fonts settle


def main(base, out, prefix):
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
                page.on("console", lambda m: m.type == "error" and errors.append(m.text))
                sign_in(page, base, username, password, out)
                games_page(page, base)
                framed = page.evaluate("() => document.documentElement.classList.contains('in-kolibri')")
                name = "%s-games-%s-%s.png" % (prefix, who, size_name)
                page.screenshot(path=os.path.join(out, name), full_page=True)
                print("%s (Kolibri's frame: %s)" % (name, framed), flush=True)
                if prefix == "after" and not framed:
                    problems.append("%s: no Kolibri frame" % name)
                if page.locator("#view .error, #view .problem-page").count():
                    problems.append("%s: the page shows an error" % name)
                if prefix == "after":
                    # Kolibri's side menu, opened from its app bar
                    toggle = page.get_by_role("button", name=re.compile("menu|navigation", re.I)).locator("visible=true").first
                    try:
                        try:
                            toggle.click(timeout=10000)
                        except Exception:                       # phone widths: click the button directly
                            page.evaluate("""() => [...document.querySelectorAll('button')]
                                .find(b => /menu|navigation/i.test(b.getAttribute('aria-label') || '')).click()""")
                        page.wait_for_timeout(1200)
                        menu = "%s-menu-%s-%s.png" % (prefix, who, size_name)
                        page.screenshot(path=os.path.join(out, menu))
                        print(menu, flush=True)
                    except Exception as e:                      # keep going: the menu is a nice-to-have shot
                        problems.append("%s: couldn't open Kolibri's side menu (%s)" % (name, str(e).splitlines()[0]))
                    if who == "learner":
                        page.goto(base + "en/learn/#/home")
                        page.wait_for_timeout(5000)
                        welcome = page.get_by_role("button", name=re.compile("continue", re.I))
                        if welcome.count():                      # Kolibri's first-visit welcome dialog
                            welcome.first.click()
                            page.wait_for_timeout(1000)
                        learn = "kolibri-learn-%s-%s.png" % (who, size_name)
                        page.screenshot(path=os.path.join(out, learn), full_page=True)
                        print(learn, flush=True)
                for e in errors:
                    print("  browser error: %s" % e[:300], flush=True)
                context.close()
        browser.close()
    if problems:
        print("\n".join(problems))
        sys.exit(1)


if __name__ == "__main__":
    main(*sys.argv[1:4])
