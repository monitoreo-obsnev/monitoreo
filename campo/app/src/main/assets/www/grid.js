/*
 * MonitorEO Campo: the pixel grid of Sentinel-2, Landsat or MODIS over an area, computed on the phone (global CampoGrid).
 *
 * The app asks Earth Engine first (Geometry.coveringGrid in the projection of the latest image, app.js); this file is
 * the fallback without Earth Engine, and the check that both agree. Nothing here needs the network nor a library:
 *
 * - UTM (WGS84) by the Krüger series of 6th order, forward and inverse (Karney 2011,
 *   https://doi.org/10.1007/s00190-011-0445-3);
 * - the sinusoidal projection of MODIS, on the sphere of R = 6 371 007.181 m (Wolfe et al. 1998,
 *   https://doi.org/10.1109/36.701082);
 * - the edges of the pixels of each product, as Earth Engine gives them (verified on 2026-12-09): Sentinel-2 L2A on
 *   multiples of 10 or 20 m; Landsat Collection 2 Level-2 at 15 m from the multiples of 30 m, and in the south (EPSG:327zz)
 *   y at 25 m (the USGS grids it in the northern zone with negative y: 15 + 10 000 000 mod 30 = 25); MODIS C6.1 from
 *   x0 = -20 015 109.354, y0 = 10 007 554.677, with cells of 1 111 950.5197665233 m / (4800, 2400 or 1200).
 *
 * Before computing, a self-test checks that the projections reproduce values of Earth Engine (Geometry.transform with no
 * margin of error) to 1 cm, and that the centre of the pixel that holds a centre of coveringGrid is that centre; then the
 * area has to be inside the domain where this grid is right. If anything fails there is no grid, and the reason.
 *
 * Errors and warnings are {msg, args}: the Spanish text of the app, translated with t(msg, ...args) (CampoGrid.text).
 * A cell is [cx, cy, x0, y0, x1, y1, …]: its centre and its ring (without repeating the first vertex), in lon/lat
 * rounded to 1e-7° (about 1 cm).
 */
(function (root) {
  'use strict';

  var MAX = 20000;  // pixels of a grid, at most
  var D2R = Math.PI / 180;

  // The sensors: the collection and the band of the projection in Earth Engine, the size of the pixel and its grid
  var MODIS_CELL = 1111950.5197665233;
  var SENSORS = [
    {id: 's2-10', name: 'Sentinel-2 · 10 m', coll: 'COPERNICUS/S2_SR_HARMONIZED', band: 'B4', kind: 's2', scale: 10},
    {id: 's2-20', name: 'Sentinel-2 · 20 m', coll: 'COPERNICUS/S2_SR_HARMONIZED', band: 'B11', kind: 's2', scale: 20},
    {id: 'landsat', name: 'Landsat · 30 m', short: 'Landsat', coll: 'LANDSAT/LC08/C02/T1_L2', band: 'SR_B4', kind: 'landsat', scale: 30},
    {id: 'modis-250', name: 'MODIS · 250 m', coll: 'MODIS/061/MOD09GQ', band: 'sur_refl_b01', kind: 'modis', scale: MODIS_CELL / 4800},
    {id: 'modis-500', name: 'MODIS · 500 m', coll: 'MODIS/061/MOD09GA', band: 'sur_refl_b03', kind: 'modis', scale: MODIS_CELL / 2400},
    {id: 'modis-1000', name: 'MODIS · 1000 m', coll: 'MODIS/061/MOD11A1', band: 'LST_Day_1km', kind: 'modis', scale: MODIS_CELL / 1200}
  ];
  function sensor(id) { return SENSORS.filter(function (s) { return s.id === id; })[0] || SENSORS[0]; }

  function err(msg) { return {msg: msg, args: Array.prototype.slice.call(arguments, 1)}; }
  function fill(s, args) {
    return String(s).replace(/\{(\d+)\}/g, function (m, k) { return args[+k] !== undefined ? String(args[+k]) : m; });
  }
  /** The text of an error or warning {msg, args}, in the language of the app when there is one (t of i18n.js). */
  function text(m) {
    if (!m) return '';
    if (typeof m === 'string') return m;
    return typeof root.t === 'function' ? root.t.apply(null, [m.msg].concat(m.args || [])) : fill(m.msg, m.args || []);
  }

  // UTM: Krüger series of 6th order (Karney 2011, eqs. 35–36) ------------------------------------------------------

  var A_ = 6378137, F_ = 1 / 298.257223563, K0 = 0.9996, FE = 500000, FN_S = 10000000;
  var N = F_ / (2 - F_), E2 = F_ * (2 - F_), E = Math.sqrt(E2);
  var n2 = N * N, n3 = n2 * N, n4 = n3 * N, n5 = n4 * N, n6 = n5 * N;
  var RA = A_ / (1 + N) * (1 + n2 / 4 + n4 / 64 + n6 / 256);
  var ALPHA = [
    N / 2 - 2 * n2 / 3 + 5 * n3 / 16 + 41 * n4 / 180 - 127 * n5 / 288 + 7891 * n6 / 37800,
    13 * n2 / 48 - 3 * n3 / 5 + 557 * n4 / 1440 + 281 * n5 / 630 - 1983433 * n6 / 1935360,
    61 * n3 / 240 - 103 * n4 / 140 + 15061 * n5 / 26880 + 167603 * n6 / 181440,
    49561 * n4 / 161280 - 179 * n5 / 168 + 6601661 * n6 / 7257600,
    34729 * n5 / 80640 - 3418889 * n6 / 1995840,
    212378941 * n6 / 319334400
  ];
  var BETA = [
    N / 2 - 2 * n2 / 3 + 37 * n3 / 96 - n4 / 360 - 81 * n5 / 512 + 96199 * n6 / 604800,
    n2 / 48 + n3 / 15 - 437 * n4 / 1440 + 46 * n5 / 105 - 1118711 * n6 / 3870720,
    17 * n3 / 480 - 37 * n4 / 840 - 209 * n5 / 4480 + 5569 * n6 / 90720,
    4397 * n4 / 161280 - 11 * n5 / 504 - 830251 * n6 / 7257600,
    4583 * n5 / 161280 - 108847 * n6 / 3991680,
    20648693 * n6 / 638668800
  ];
  function atanh(x) { return 0.5 * Math.log((1 + x) / (1 - x)); }
  function asinh(x) { return Math.log(x + Math.sqrt(x * x + 1)); }
  function sinh(x) { return (Math.exp(x) - Math.exp(-x)) / 2; }
  function cosh(x) { return (Math.exp(x) + Math.exp(-x)) / 2; }
  function taup(tau) {  // the tangent of the conformal latitude
    var s = sinh(E * atanh(E * tau / Math.sqrt(1 + tau * tau)));
    return tau * Math.sqrt(1 + s * s) - s * Math.sqrt(1 + tau * tau);
  }
  function lon0(zone) { return (zone - 1) * 6 - 180 + 3; }
  function utmZone(lon) { return Math.min(60, Math.floor((lon + 180) / 6) + 1); }

  function utmForward(lon, lat, zone, south) {
    var lam = (lon - lon0(zone)) * D2R, tp = taup(Math.tan(lat * D2R));
    var xip = Math.atan2(tp, Math.cos(lam)), etap = asinh(Math.sin(lam) / Math.sqrt(tp * tp + Math.cos(lam) * Math.cos(lam)));
    var xi = xip, eta = etap;
    for (var j = 1; j <= 6; j++) {
      xi += ALPHA[j - 1] * Math.sin(2 * j * xip) * cosh(2 * j * etap);
      eta += ALPHA[j - 1] * Math.cos(2 * j * xip) * sinh(2 * j * etap);
    }
    return [FE + K0 * RA * eta, (south ? FN_S : 0) + K0 * RA * xi];
  }
  function utmInverse(x, y, zone, south) {
    var xi = (y - (south ? FN_S : 0)) / (K0 * RA), eta = (x - FE) / (K0 * RA), xip = xi, etap = eta;
    for (var j = 1; j <= 6; j++) {
      xip -= BETA[j - 1] * Math.sin(2 * j * xi) * cosh(2 * j * eta);
      etap -= BETA[j - 1] * Math.cos(2 * j * xi) * sinh(2 * j * eta);
    }
    var sh = sinh(etap), c = Math.cos(xip);
    var tp = Math.sin(xip) / Math.sqrt(sh * sh + c * c), lam = Math.atan2(sh, c);
    var tau = tp;
    for (var i = 0; i < 30; i++) {  // Newton on tau (Karney 2011, eqs. 19–21)
      var ti = taup(tau);
      var d = (tp - ti) / Math.sqrt(1 + ti * ti) * (1 + (1 - E2) * tau * tau) / ((1 - E2) * Math.sqrt(1 + tau * tau));
      tau += d;
      if (Math.abs(d) < 1e-14) break;
    }
    return [lon0(zone) + lam / D2R, Math.atan(tau) / D2R];
  }

  // MODIS sinusoidal, on the sphere of the MODIS grid -----------------------------------------------------------------

  var R_SIN = 6371007.181;
  function sinForward(lon, lat) { return [R_SIN * lon * D2R * Math.cos(lat * D2R), R_SIN * lat * D2R]; }
  function sinInverse(x, y) { var phi = y / R_SIN; return [x / (R_SIN * Math.cos(phi)) / D2R, phi / D2R]; }

  // The grid of a sensor over an area: its projection, and the origin and size of its pixels ----------------------------

  /** {crs, fwd(lon, lat) → [x, y], inv(x, y) → [lon, lat], ox, oy, cell, zone, south} of SENSOR at the area BOUNDS
   * ([s, w, n, e]), with the UTM zone of its centre. */
  function grid(sen, bounds) {
    var s = typeof sen === 'string' ? sensor(sen) : sen;
    var lat = (bounds[0] + bounds[2]) / 2, lon = (bounds[1] + bounds[3]) / 2;
    if (s.kind === 'modis') {
      return {crs: 'SR-ORG:6974', fwd: sinForward, inv: sinInverse, ox: -20015109.354, oy: 10007554.677, cell: s.scale};
    }
    var zone = utmZone(lon), south = lat < 0;
    var g = {crs: 'EPSG:' + (south ? 327 : 326) + ('0' + zone).slice(-2), zone: zone, south: south, cell: s.scale,
      fwd: function (lo, la) { return utmForward(lo, la, zone, south); },
      inv: function (x, y) { return utmInverse(x, y, zone, south); }};
    if (s.kind === 'landsat') { g.ox = 15; g.oy = south ? 25 : 15; } else { g.ox = 0; g.oy = 0; }
    return g;
  }

  /** The extent of the area in the projection: its 4 corners and 8 points between them on each side (the sides are not
   * straight in the projection), and the indices of the pixels that cover it. */
  function extent(g, bounds) {
    var s = bounds[0], w = bounds[1], n = bounds[2], e = bounds[3], xs = [], ys = [];
    for (var k = 0; k <= 9; k++) {
      var f = k / 9;
      [[w + f * (e - w), s], [w + f * (e - w), n], [w, s + f * (n - s)], [e, s + f * (n - s)]].forEach(function (p) {
        var q = g.fwd(p[0], p[1]);
        xs.push(q[0]); ys.push(q[1]);
      });
    }
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    var i0 = Math.floor((x0 - g.ox) / g.cell), i1 = Math.floor((x1 - g.ox) / g.cell);
    var j0 = Math.floor((y0 - g.oy) / g.cell), j1 = Math.floor((y1 - g.oy) / g.cell);
    return {i0: i0, i1: i1, j0: j0, j1: j1, n: (i1 - i0 + 1) * (j1 - j0 + 1)};
  }

  /** The centre [lon, lat] of the pixel of G that holds the point LON, LAT. */
  function centreOf(g, lon, lat) {
    var p = g.fwd(lon, lat), i = Math.floor((p[0] - g.ox) / g.cell), j = Math.floor((p[1] - g.oy) / g.cell);
    return g.inv(g.ox + (i + 0.5) * g.cell, g.oy + (j + 0.5) * g.cell);
  }

  /** Metres between two points (lon/lat) that are close. */
  function metres(a, b) {
    var dy = (a[1] - b[1]) * 111320, dx = (a[0] - b[0]) * 111320 * Math.cos((a[1] + b[1]) / 2 * D2R);
    return Math.sqrt(dx * dx + dy * dy);
  }

  // The self-test: values of Earth Engine (Geometry.transform with no margin of error, and centres of coveringGrid in
  // Sierra Nevada), 2026-12-09
  var TRANSFORMS = [  // [kind, zone, south, x, y, lon, lat]
    ['utm', 30, false, 464455, 4105375, -3.3999814726152, 37.09399992281819],
    ['utm', 20, true, 300015, 7055025, -65.00856368091712, -26.611481252988952],
    ['utm', 32, false, 801234.5, 6654321.5, 14.390923882938697, 59.915901726750725],
    ['utm', 30, false, 166021.44, 0, -6.000000027679968, 0],
    ['utm', 33, false, 500000, 9000000, 15, 81.06088097496355],
    ['sin', 0, false, -6000000.5, -3000000.25, -60.5489009747868, -26.979620016094884],
    ['sin', 0, false, 1234567, 5555555, 17.25921051269303, 49.96225012931783]
  ];
  var CENTRES = [  // [sensor, lon, lat]
    ['s2-10', -3.3999814726152, 37.09399992281819],
    ['landsat', -3.399925444767769, 37.09404517783917],
    ['modis-250', -3.3993562925923446, 37.09479167054681]
  ];
  var tested = null;
  /** null if the projections of the phone reproduce those of Earth Engine, else the error (computed once). */
  function selfTest() {
    if (tested !== null) return tested || null;
    var worst = 0, what = '';
    TRANSFORMS.forEach(function (c) {
      var inv = c[0] === 'utm' ? utmInverse(c[3], c[4], c[1], c[2]) : sinInverse(c[3], c[4]);
      var fwd = c[0] === 'utm' ? utmForward(c[5], c[6], c[1], c[2]) : sinForward(c[5], c[6]);
      var e1 = metres(inv, [c[5], c[6]]), e2 = Math.sqrt(Math.pow(fwd[0] - c[3], 2) + Math.pow(fwd[1] - c[4], 2));
      var e = Math.max(isFinite(e1) ? e1 : Infinity, isFinite(e2) ? e2 : Infinity);
      if (!(e <= worst)) { worst = e; what = c[0] + ' ' + c[3] + ' ' + c[4]; }
    });
    var bad = !(worst < 0.01) ? what + ': ' + (isFinite(worst) ? worst.toFixed(3) + ' m' : 'NaN') : '';
    CENTRES.forEach(function (c) {
      var g = grid(c[0], [c[2], c[1], c[2], c[1]]), e = metres(centreOf(g, c[1], c[2]), [c[1], c[2]]);
      if (!(e < 0.05) && !bad) bad = c[0] + ': ' + (isFinite(e) ? e.toFixed(3) + ' m' : 'NaN');
    });
    tested = bad ? err('las proyecciones del teléfono no reproducen las de Earth Engine ({0})', bad) : false;
    return tested || null;
  }

  // The checks before computing, and the warnings --------------------------------------------------------------------

  function overlaps(b, s, w, n, e) { return b[0] < n && b[2] > s && b[1] < e && b[3] > w; }
  function round(x, d) { return Math.round(x * Math.pow(10, d)) / Math.pow(10, d); }

  /** {error, warnings, n, g, ext} of the grid of SENSOR over BOUNDS ([s, w, n, e]) computed on the phone: error is the
   * reason why it cannot be (null if it can), warnings what to know of the grid computed anyway, n its pixels. */
  function check(sen, bounds) {
    var s = typeof sen === 'string' ? sensor(sen) : sen, out = {error: null, warnings: [], n: 0, sensor: s};
    var b = bounds;
    if (!b || b.length !== 4 || !b.every(function (x) { return typeof x === 'number' && isFinite(x); }) ||
        b[0] >= b[2] || b[1] >= b[3] || b[0] < -90 || b[2] > 90 || b[1] < -180 || b[3] > 180) {
      out.error = err('zona no válida');
      return out;
    }
    var test = selfTest();
    if (test) { out.error = test; return out; }
    if (s.kind === 'modis') {
      if (b[0] < -85 || b[2] > 85) { out.error = err('la grilla de MODIS no se calcula en el teléfono cerca de los polos'); return out; }
    } else {
      if (b[0] < -80 || b[2] > 84) { out.error = err('UTM solo llega de 80° S a 84° N'); return out; }
      if (overlaps(b, 56, 3, 64, 6) || overlaps(b, 72, 0, 84, 42)) {
        out.error = err('zona con excepciones de UTM (Noruega, Svalbard): calcúlala con Earth Engine');
        return out;
      }
      if (b[0] < 0 && b[2] > 0) { out.error = err('la zona cruza el ecuador: divídela o calcúlala con Earth Engine'); return out; }
    }
    var g = grid(s, b);
    out.g = g;
    out.crs = g.crs;
    // the projection goes and comes back in the corners and the centre
    var worst = 0;
    [[b[1], b[0]], [b[3], b[0]], [b[1], b[2]], [b[3], b[2]], [(b[1] + b[3]) / 2, (b[0] + b[2]) / 2]].forEach(function (p) {
      var q = g.fwd(p[0], p[1]), r = g.inv(q[0], q[1]), e = metres(r, p);
      worst = Math.max(worst, isFinite(e) ? e : Infinity);
    });
    if (!(worst < 0.001)) {
      out.error = err('la proyección no va y vuelve en esta zona (error {0} m)', isFinite(worst) ? round(worst, 4) : 'NaN');
      return out;
    }
    out.ext = extent(g, b);
    out.n = out.ext.n;
    if (out.n > MAX) { out.error = err('demasiados píxeles ({0}; máx. {1}): acerca el mapa', out.n, MAX); return out; }
    if (out.n < 1) { out.error = err('la zona no tiene píxeles'); return out; }
    if (s.kind !== 'modis') {
      var zw = utmZone(b[1]), ze = utmZone(b[3]);
      if (zw !== ze) out.warnings.push(err('la zona cruza el límite de las zonas UTM {0} y {1}: la grilla es la de la zona {2}', zw, ze, g.zone));
      else {
        var west = lon0(g.zone) - 3, edge = Math.min(b[1] - west, west + 6 - b[3]);
        if (edge < (s.kind === 's2' ? 0.6 : 1.6)) {
          out.warnings.push(err('cerca del límite de la zona UTM {0}: algunas imágenes de {1} pueden venir en la zona vecina, con otra grilla',
            g.zone, s.short || s.name.split(' ·')[0]));
        }
      }
    }
    return out;
  }

  /** The pixels of SENSOR over BOUNDS, to show before downloading: those of the projected extent, or, where the phone
   * cannot project the area, its surface over that of a pixel. */
  function estimate(sen, bounds) {
    var s = typeof sen === 'string' ? sensor(sen) : sen, b = bounds;
    try {
      var g = grid(s, b), ext = extent(g, b);
      if (isFinite(ext.n) && ext.n > 0) return ext.n;
    } catch (e) { /* below */ }
    var h = (b[2] - b[0]) * 111320, w = (b[3] - b[1]) * 111320 * Math.cos((b[0] + b[2]) / 2 * D2R);
    return Math.max(1, Math.ceil(h / s.scale) * Math.ceil(w / s.scale));
  }

  /** The grid computed on the phone: {cells, crs, n, warnings, source: 'phone'}; throws {msg, args} if it cannot be. */
  function compute(sen, bounds) {
    var c = check(sen, bounds);
    if (c.error) throw c.error;
    var g = c.g, x = c.ext, ni = x.i1 - x.i0 + 1, nj = x.j1 - x.j0 + 1, b = bounds;
    var corners = new Array((ni + 1) * (nj + 1));  // the inverse of each corner, once (shared by up to 4 cells)
    for (var jj = 0; jj <= nj; jj++) {
      for (var ii = 0; ii <= ni; ii++) {
        corners[jj * (ni + 1) + ii] = g.inv(g.ox + (x.i0 + ii) * g.cell, g.oy + (x.j0 + jj) * g.cell);
      }
    }
    var cells = [];
    for (var j = 0; j < nj; j++) {
      for (var i = 0; i < ni; i++) {
        var ring = [corners[j * (ni + 1) + i], corners[j * (ni + 1) + i + 1], corners[(j + 1) * (ni + 1) + i + 1], corners[(j + 1) * (ni + 1) + i]];
        var lo0 = Infinity, lo1 = -Infinity, la0 = Infinity, la1 = -Infinity;
        ring.forEach(function (p) { lo0 = Math.min(lo0, p[0]); lo1 = Math.max(lo1, p[0]); la0 = Math.min(la0, p[1]); la1 = Math.max(la1, p[1]); });
        if (!(lo0 < b[3] && lo1 > b[1] && la0 < b[2] && la1 > b[0])) continue;  // outside the area
        var ctr = g.inv(g.ox + (x.i0 + i + 0.5) * g.cell, g.oy + (x.j0 + j + 0.5) * g.cell);
        var cell = [r7(ctr[0]), r7(ctr[1])];
        ring.forEach(function (p) { cell.push(r7(p[0]), r7(p[1])); });
        cells.push(cell);
      }
    }
    if (!cells.length) throw err('la zona no tiene píxeles');
    return {cells: cells, crs: g.crs, n: cells.length, warnings: c.warnings, source: 'phone'};
  }
  function r7(v) { return Math.round(v * 1e7) / 1e7; }

  // The answer of Earth Engine ----------------------------------------------------------------------------------------

  /** The cells of the list that Earth Engine gave ([[centre, ring], …], ring closed and in lon/lat), which has to have
   * N rows. The rings of big cells (MODIS 1 km) have vertices in the middle of their sides: all of them are kept. */
  function fromEE(list, n) {
    if (!Array.isArray(list) || list.length !== n) throw err('Earth Engine devolvió una grilla incompleta');
    return list.map(function (row) {
      var c = row && row[0], r = row && row[1];
      if (!Array.isArray(c) || c.length < 2 || !Array.isArray(r) || r.length < 4) throw err('Earth Engine devolvió una celda no válida');
      var cell = [r7(c[0]), r7(c[1])];
      var last = r.length - 1;
      if (r[last] && r[0] && r[last][0] === r[0][0] && r[last][1] === r[0][1]) last--;  // the vertex that closes it
      for (var k = 0; k <= last; k++) {
        if (!Array.isArray(r[k]) || !isFinite(r[k][0]) || !isFinite(r[k][1])) throw err('Earth Engine devolvió una celda no válida');
        cell.push(r7(r[k][0]), r7(r[k][1]));
      }
      if (!cell.every(isFinite) || cell.length < 8) throw err('Earth Engine devolvió una celda no válida');
      return cell;
    });
  }

  /** Whether the CRS of Earth Engine names the projection that the phone would use. */
  function sameCrs(eeCrs, crs) {
    eeCrs = String(eeCrs || '');
    if (crs === 'SR-ORG:6974') return eeCrs === crs || /sinusoidal/i.test(eeCrs);
    return eeCrs === crs;
  }
  /** The CRS of Earth Engine, short: a WKT of the sinusoidal projection of MODIS is SR-ORG:6974. */
  function crsLabel(eeCrs) {
    eeCrs = String(eeCrs || '');
    if (eeCrs.length <= 40) return eeCrs;
    return /sinusoidal/i.test(eeCrs) ? 'SR-ORG:6974' : 'WKT';
  }

  /** Whether the grid of Earth Engine (CELLS in CRS) is that of the phone: the same CRS, and the first, middle and last
   * centres within 5 cm of the local centres of the pixels that hold them. */
  function agree(sen, bounds, cells, eeCrs) {
    try {
      var c = check(sen, bounds);
      if (c.error && !c.g) return false;
      var g = c.g || grid(sen, bounds);
      if (!sameCrs(eeCrs, g.crs) || !cells.length) return false;
      return [cells[0], cells[Math.floor(cells.length / 2)], cells[cells.length - 1]].every(function (cell) {
        return metres(centreOf(g, cell[0], cell[1]), [cell[0], cell[1]]) < 0.05;
      });
    } catch (e) { return false; }
  }

  // On the map --------------------------------------------------------------------------------------------------------

  /** Whether the point LON, LAT is inside CELL (its ring of N vertices). */
  function inside(cell, lon, lat) {
    var hit = false;
    for (var a = 2, b = cell.length - 2; a < cell.length; b = a, a += 2) {
      var xa = cell[a], ya = cell[a + 1], xb = cell[b], yb = cell[b + 1];
      if ((ya > lat) !== (yb > lat) && lon < (xb - xa) * (lat - ya) / (yb - ya) + xa) hit = !hit;
    }
    return hit;
  }
  /** The index of the cell of CELLS that holds LON, LAT, or -1. */
  function cellAt(cells, lon, lat) {
    for (var k = 0; k < cells.length; k++) if (inside(cells[k], lon, lat)) return k;
    return -1;
  }
  /** What to draw for a pixel of SCALE m when a pixel of the screen is MPP m: 0 the outline of the area, 1 also the
   * cells, 2 also their centres; and the radius of the centres. */
  function level(scale, mpp) {
    var px = scale / mpp;
    return {level: px < 3 ? 0 : px < 9 ? 1 : 2, px: px, radius: Math.min(4.5, Math.max(2, px / 7))};
  }

  root.CampoGrid = {
    MAX: MAX, SENSORS: SENSORS, sensor: sensor, text: text,
    utmForward: utmForward, utmInverse: utmInverse, sinForward: sinForward, sinInverse: sinInverse, utmZone: utmZone,
    grid: grid, centreOf: centreOf, metres: metres, selfTest: selfTest, check: check, estimate: estimate, compute: compute,
    fromEE: fromEE, agree: agree, sameCrs: sameCrs, crsLabel: crsLabel, inside: inside, cellAt: cellAt, level: level
  };
})(typeof window !== 'undefined' ? window : globalThis);
