/* Adds "Games" to Kolibri's side menu, and the games page's tabs to Kolibri's app bar. Hand-written, so the
 * plugin needs no JavaScript build step. It uses the same shared module that Kolibri's own plugins use for
 * their menu entries; if that isn't there (a different Kolibri version), it quietly does nothing.
 *
 * - Kolibri sorts its menu by role first, then by address, so "Games" (/edugame_hub/) would come before Learn
 *   (/learn/). Giving it the learner role puts it just below Learn: it's then shown to everyone who has signed
 *   in, and not to guests, who couldn't play without signing in anyway.
 * - The tabs: Kolibri's app bar shows the "routes" of the menu entry whose address is the current page, as
 *   links to named routes. static/edugame_hub.app/frame.js gives those names to the games page's addresses
 *   (TABS there must match TABS here). Coaches and administrators get the coaching tabs, as on the page. */
(function () {
  "use strict";
  var BUNDLE = "edugame_hub.side_nav";

  // label, the address after "#", the route's name, and an icon from Kolibri's own set (one-colour icons only,
  // like the rest of the app bar); "staff" tabs are for coaches and administrators.
  var TABS = [
    { label: "Games", route: "/games", name: "EDUGAME_HUB_GAMES", icon: "app" },
    { label: "Scoreboards", route: "/board", name: "EDUGAME_HUB_BOARDS", icon: "allUsers" },
    { label: "Challenges", route: "/challenges", name: "EDUGAME_HUB_CHALLENGES", icon: "timer", staff: true },
    { label: "Results", route: "/results", name: "EDUGAME_HUB_RESULTS", icon: "reports", staff: true },
    { label: "Settings", route: "/settings", name: "EDUGAME_HUB_SETTINGS", icon: "settings", staff: true },
    { label: "Setup", route: "/setup", name: "EDUGAME_HUB_SETUP", icon: "tune", staff: true }
  ];

  function mod(core, name) {
    var m = core[name];
    return m && m.__esModule && "default" in m ? m["default"] : m;
  }

  try {
    var template = document.querySelector('template[data-plugin="' + BUNDLE + '"]');
    var data = template ? JSON.parse(template.innerHTML.trim() || "{}") : {};
    var core = window.kolibriCoreAppGlobal;
    var nav = core && core["kolibri/composables/useNav"];
    if (!data.url || !nav || typeof nav.registerNavItem !== "function") return;
    var constants = mod(core, "kolibri/constants") || {};
    var useUser = mod(core, "kolibri/composables/useUser");
    var learner = (constants.UserKinds && constants.UserKinds.LEARNER) || "learner";

    nav.registerNavItem({
      url: data.url,
      label: data.label || "Games",
      icon: data.icon || "star",
      role: learner,
      get routes() {
        var staff = false;
        try {
          var u = typeof useUser === "function" ? useUser() : null;
          if (u && !u.isUserLoggedIn.value) return [];
          staff = !!u && (u.isCoach.value || u.isAdmin.value || u.isSuperuser.value);
        } catch (e) { /* show the learners' tabs */ }
        return TABS.filter(function (t) { return staff || !t.staff; }).map(function (t) {
          return { label: t.label, route: t.route, name: t.name, icon: t.icon };
        });
      }
    });
  } catch (e) {
    if (window.console) console.warn("Edugame Hub: couldn't add the menu link", e);
  }
})();
