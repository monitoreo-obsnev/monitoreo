// Lo común de las pruebas de campo/tools: las funciones de la app, leídas de app.js para no probar una copia, y la
// comprobación de que cada resultado tiene un valor.
var fs = require('fs'), path = require('path'), vm = require('vm');
var APP = path.join(__dirname, '..', 'app', 'src', 'main', 'assets', 'www', 'app.js');

// Las funciones NAMES de app.js (con la sangría de sus otras funciones), con las variables GLOBALS que usan (mo, ee)
exports.fromApp = function (names, globals) {
  var app = fs.readFileSync(APP, 'utf8');
  var source = names.map(function (name) {
    var found = new RegExp('\\n  function ' + name + '\\((?:.*\\}\\n|[\\s\\S]*?\\n  \\}\\n)').exec(app);
    if (!found) throw new Error('app.js no tiene la función ' + name);
    return found[0];
  }).join('');
  var keys = Object.keys(globals);
  var make = vm.runInThisContext('(function (' + keys.join(', ') + ') {' + source + '\nreturn {' + names.join(', ') + '};})',
                                 {filename: 'app.js'});
  return make.apply(null, keys.map(function (k) { return globals[k]; }));
};

// check(LABEL, ROWS, KEY): si ningún elemento de ROWS (una lista o un objeto) tiene un número en KEY, lo dice con SAY y
// lo apunta en check.failed()
exports.checker = function (say) {
  var failed = [];
  function check(label, rows, key) {
    if ([].concat(rows).some(function (r) { return r && typeof r[key] === 'number' && isFinite(r[key]); })) return true;
    failed.push(label);
    say('sin valor: ' + label + ' (' + key + ')');
    return false;
  }
  check.failed = function () { return failed.slice(); };
  return check;
};
