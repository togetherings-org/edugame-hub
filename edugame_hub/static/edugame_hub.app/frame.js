/* Edugame Hub inside Kolibri's own page frame: Kolibri's app bar, side menu and colours around the games page.
 *
 * Hand-written, like side_nav.js, so the plugin needs no JavaScript build step. Kolibri's own plugins are built
 * with webpack and take Vue, Kolibri's store, router and page components from window.kolibriCoreAppGlobal; this
 * does the same by hand: it registers as a Kolibri module, and once Kolibri is ready it mounts Kolibri's
 * AppBarPage on the page's <rootvue>, with an empty box in it for the games page (assets/app.js).
 *
 * The games page itself stays plain JavaScript: this script only makes the box, copies Kolibri's theme colours
 * into the Hub's CSS variables, and tells app.js to start ("edugame-hub:frame-ready"). If anything here fails
 * (another Kolibri version, a missing component), it falls back to the Hub's own header, so learners still get
 * a working page.
 */
(function () {
  "use strict";
  var NAME = "edugame_hub.app";
  var started = false;

  // The games page's tabs in Kolibri's app bar: the names Kolibri's tab links point to, for the page's own
  // addresses (must match TABS in static/edugame_hub.side_nav/side_nav.js). Kolibri's router only names them, so
  // its tab links have somewhere to point and the open tab is highlighted; app.js still draws every page.
  var TAB_ROUTES = [
    { name: "EDUGAME_HUB_GAMES", path: "/games" },
    { name: "EDUGAME_HUB_BOARDS", path: "/board" },
    { name: "EDUGAME_HUB_CHALLENGES", path: "/challenges" },
    { name: "EDUGAME_HUB_RESULTS", path: "/results" },
    { name: "EDUGAME_HUB_SETTINGS", path: "/settings" },
    { name: "EDUGAME_HUB_SETUP", path: "/setup" }
  ];

  function mod(name) {
    var core = window.kolibriCoreAppGlobal;
    var m = core && core[name];
    return m && m.__esModule && "default" in m ? m["default"] : m;
  }

  // The parts of the games page that app.js fills in: a toolbar (the play page's controls), the page, a toast.
  function hubParts(withBrand) {
    var frag = document.createDocumentFragment();
    var bar = document.createElement("header");
    bar.className = "bar";
    if (withBrand) {
      var brand = document.createElement("a");
      brand.className = "brand";
      brand.href = "#/";
      brand.textContent = "Games";
      bar.appendChild(brand);
    }
    var mid = document.createElement("div");
    mid.className = "bar-mid";
    mid.id = "bar-mid";
    var end = document.createElement("nav");
    end.className = "bar-end";
    end.id = "bar-end";
    bar.appendChild(mid);
    bar.appendChild(end);
    var main = document.createElement("main");
    main.id = "view";
    main.tabIndex = -1;
    var toast = document.createElement("div");
    toast.className = "toast";
    toast.id = "toast";
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-live", "polite");
    toast.hidden = true;
    frag.appendChild(bar);
    frag.appendChild(main);
    frag.appendChild(toast);
    return frag;
  }

  function go() {
    if (started) return;
    started = true;
    document.dispatchEvent(new CustomEvent("edugame-hub:frame-ready"));
  }

  // Without Kolibri's frame: the Hub's own header, as on the standalone server.
  function fallback(reason) {
    if (started) return;
    if (window.console && reason) console.warn("Edugame Hub: showing the games page without Kolibri's frame:", reason);
    document.documentElement.classList.remove("in-kolibri");
    var root = document.querySelector("rootvue") || document.getElementById("hub-root");
    var box = document.createElement("div");
    box.id = "hub-root";
    box.appendChild(hubParts(true));
    if (root && root.parentNode) root.parentNode.replaceChild(box, root);
    else document.body.insertBefore(box, document.body.firstChild);
    go();
  }

  // Kolibri's theme colours, as the Hub's CSS variables (assets/app.css), so the games page matches Kolibri.
  function copyTheme(vm) {
    var t = vm.$themeTokens || {}, p = vm.$themePalette || {}, b = vm.$themeBrand || {};
    var grey = p.grey || {}, primary = (b.primary || {});
    var set = {
      "--paper": grey.v_100,
      "--surface": t.surface,
      "--sunk": grey.v_100,
      "--ink": t.text,
      "--muted": t.annotation,
      "--line": t.fineLine,
      "--action": t.primary,
      "--action-ink": t.textInverted,
      "--action-soft": primary.v_100,
      "--ok": t.success,
      "--danger": t.error
    };
    var style = document.documentElement.style;
    Object.keys(set).forEach(function (k) { if (set[k]) style.setProperty(k, set[k]); });
    // A dark Kolibri (a dark theme plugin changes these colours before the page is drawn): the Hub's own dark
    // colours for what Kolibri has no colour for, and color-scheme: dark, which games in their frames see.
    document.documentElement.classList.toggle("kolibri-is-dark", isDark(t.surface));
  }

  function isDark(hex) {
    var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex || "");
    if (!m) return false;
    var rgb = [m[1], m[2], m[3]].map(function (h) { return parseInt(h, 16) / 255; });
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] < 0.4;
  }

  function ready() {
    try {
      var Vue = mod("vue"), store = mod("kolibri/store"), router = mod("kolibri/router");
      var heartbeat = mod("kolibri/heartbeat"), AppBarPage = mod("kolibri/components/pages/AppBarPage");
      if (!Vue || !store || !router || !AppBarPage) return fallback("a part of Kolibri isn't there");
      if (!router._vueRouter && router.initRouter) router.initRouter();
      var polling = heartbeat && heartbeat.startPolling ? heartbeat.startPolling() : Promise.resolve();
      Promise.resolve(polling).then(function () {
        var vueRouter = router.initRoutes ? router.initRoutes(TAB_ROUTES) : undefined;
        // A tab changes the address without the browser's "hashchange", so tell app.js.
        if (vueRouter && vueRouter.afterEach) vueRouter.afterEach(function () {
          document.dispatchEvent(new CustomEvent("edugame-hub:navigate"));
        });
        new Vue({
          el: "rootvue",
          store: store,
          router: vueRouter,
          render: function (h) {
            return h(AppBarPage, { props: { title: "Games" } }, [h("div", { attrs: { id: "hub-root" } })]);
          },
          mounted: function () {
            var box = document.getElementById("hub-root");
            if (!box) return fallback("no box for the games page");
            document.documentElement.classList.add("in-kolibri");
            copyTheme(this);
            box.appendChild(hubParts(false));
            go();
          }
        });
      })["catch"](function (e) { fallback(e); });
    } catch (e) {
      fallback(e);
    }
  }

  try {
    var core = window.kolibriCoreAppGlobal;
    if (!core || typeof core.registerKolibriModuleSync !== "function") {
      if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { fallback("no Kolibri core"); });
      else fallback("no Kolibri core");
    } else {
      core.registerKolibriModuleSync({ name: NAME, ready: ready });
    }
  } catch (e) {
    fallback(e);
  }
  // If Kolibri never gets ready, the games page still opens.
  setTimeout(function () { fallback("Kolibri took too long"); }, 15000);
})();
