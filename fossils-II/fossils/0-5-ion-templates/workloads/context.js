// Synthetic control workload for context prediction. Every realm evaluates the
// same library, so each realm is one more copy of each function.
//   context.js <seed> <realms> <call-context|identity>
// call-context: the caller decides the argument types, so caller context
// predicts the template. identity: one caller picks the types at random, so
// context carries no more signal than the function itself.
var [seedArg, realmsArg, mode] = scriptArgs;
var seed = (seedArg | 0) || 1;
var realms = (realmsArg | 0) || 200;
if (mode !== "call-context" && mode !== "identity") {
  throw new Error("mode must be call-context or identity");
}

function coin() {
  seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff;
  return seed & 0x10000 ? 1 : 0;
}

var LIBRARY = `
class Point { constructor(x, y) { this.x = x; this.y = y; } }
function sum(a) { var s = 0; for (var i = 0; i < a.length; i++) s += a[i]; return s; }
function area(p) { return p.x * p.y; }

function viaInts() { var t = 0, a = [1, 2, 3, 4]; for (var i = 0; i < 300; i++) t += sum(a); return t; }
function viaDoubles() { var t = 0, a = [1.5, 2.5, 3.5]; for (var i = 0; i < 300; i++) t += sum(a); return t; }
function viaLiterals() { var t = 0; for (var i = 0; i < 300; i++) t += area({x: i, y: 2}); return t; }
function viaPoints() { var t = 0; for (var i = 0; i < 300; i++) t += area(new Point(i, 2)); return t; }

function viaArrays(ints) {
  var t = 0, a = ints ? [1, 2, 3, 4] : [1.5, 2.5, 3.5];
  for (var i = 0; i < 300; i++) t += sum(a);
  return t;
}
function viaObjects(literal) {
  var t = 0;
  for (var i = 0; i < 300; i++) t += area(literal ? {x: i, y: 2} : new Point(i, 2));
  return t;
}
`;

for (var r = 0; r < realms; r++) {
  var g = newGlobal();
  g.evaluate(LIBRARY);
  if (mode === "call-context") {
    coin() ? g.viaInts() : g.viaDoubles();
    coin() ? g.viaLiterals() : g.viaPoints();
  } else {
    g.viaArrays(coin());
    g.viaObjects(coin());
  }
}
