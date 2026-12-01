/*
 * MonitorEO Campo: the appearance of the interface, light or dark.
 *
 * The mode is the one chosen in Settings (localStorage 'campo.theme'): 'auto' (that of the phone, the default),
 * 'light' or 'dark'. It is applied as <html data-theme="light|dark">, on which style.css sets its colours. This file is
 * loaded in <head>, before the page is drawn, so that it does not flash white in dark mode.
 *
 * Whether the phone is in dark mode: on Android, Android.systemDark() (MainActivity.java), as the WebView of a light
 * native theme always says light to prefers-color-scheme; on the iPhone and in the browser, prefers-color-scheme.
 * When it changes, Android calls window.campoSystemTheme() and the others fire the change of the media query.
 *
 * Every change fires the event 'campotheme' on document ({detail: {mode, dark}}): app.js redraws the charts with it and
 * tells the native part (setTheme), which colours the bars of the system.
 */
(function () {
  'use strict';

  var KEY = 'campo.theme';
  var MODES = ['auto', 'light', 'dark'];
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  var dark = false;

  function systemDark() {
    try {
      if (window.Android && typeof window.Android.systemDark === 'function') return !!window.Android.systemDark();
    } catch (e) { /* not the bridge of Android: the media query */ }
    return !!(mq && mq.matches);
  }

  function mode() {
    var v = null;
    try { v = localStorage.getItem(KEY); } catch (e) { /* no storage: auto */ }
    if (v && v.charAt(0) === '"') { try { v = JSON.parse(v); } catch (e) { v = null; } }
    return MODES.indexOf(v) >= 0 ? v : 'auto';
  }

  function apply() {
    var m = mode();
    dark = m === 'dark' || (m === 'auto' && systemDark());
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', dark ? '#1b221d' : '#ffffff');
    try { document.dispatchEvent(new CustomEvent('campotheme', {detail: {mode: m, dark: dark}})); } catch (e) { /* old WebView */ }
    return dark;
  }

  function set(m) {
    if (MODES.indexOf(m) < 0) m = 'auto';
    try { localStorage.setItem(KEY, JSON.stringify(m)); } catch (e) { /* only this session */ }
    return apply();
  }

  function onSystem() { if (mode() === 'auto') apply(); }
  if (mq) {
    if (mq.addEventListener) mq.addEventListener('change', onSystem);
    else if (mq.addListener) mq.addListener(onSystem);
  }
  window.campoSystemTheme = onSystem;  // called by MainActivity when the phone changes between light and dark

  window.CampoTheme = {mode: mode, set: set, apply: apply, isDark: function () { return dark; }, modes: MODES};
  apply();
})();
