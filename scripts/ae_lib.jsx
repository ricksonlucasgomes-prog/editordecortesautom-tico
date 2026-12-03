function log(s) { LOG.push(s); }
function hex(h) { return [parseInt(h.substr(1, 2), 16) / 255, parseInt(h.substr(3, 2), 16) / 255, parseInt(h.substr(5, 2), 16) / 255]; }
function tr(l) { return l.property("ADBE Transform Group"); }
function pr(l, n) { var m = { pos: "ADBE Position", scl: "ADBE Scale", op: "ADBE Opacity", rot: "ADBE Rotate Z", anc: "ADBE Anchor Point" }; return tr(l).property(m[n]); }
function dimsOf(p) { var vt = p.propertyValueType; if (vt == PropertyValueType.TwoD_SPATIAL || vt == PropertyValueType.ThreeD_SPATIAL) return 1; if (vt == PropertyValueType.TwoD) return 2; if (vt == PropertyValueType.ThreeD) return 3; return 1; }
function K(p, keys) {
  var i; for (i = 0; i < keys.length; i++) p.setValueAtTime(keys[i][0], keys[i][1]);
  var d = dimsOf(p);
  for (i = 0; i < keys.length; i++) { var idx = p.nearestKeyIndex(keys[i][0]), a = [], b = [];
    for (var j = 0; j < d; j++) { a.push(new KeyframeEase(0, keys[i][2] || 33.4)); b.push(new KeyframeEase(0, keys[i][3] || 33.4)); }
    try { p.setTemporalEaseAtKey(idx, a, b); } catch (e) {} }
}
function maskRect(l, x, y, w, h, feather) { var m = l.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"), s = new Shape(); s.vertices = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]; s.closed = true; m.property("ADBE Mask Shape").setValue(s); if (feather) m.property("ADBE Mask Feather").setValue([feather, feather]); return m; }
function fx(l, match, props) { var e = l.property("ADBE Effect Parade").addProperty(match); if (props) for (var k in props) { try { e.property(k).setValue(props[k]); } catch (er) { log("fx prop fail " + match + "." + k + ": " + er); } } return e; }
function shapeRect(c, name, w, h, x, y, col, round) {
  var l = c.layers.addShape(); l.name = name; var g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"), v = g.property("ADBE Vectors Group");
  var r = v.addProperty("ADBE Vector Shape - Rect"); r.property("ADBE Vector Rect Size").setValue([w, h]); if (round) r.property("ADBE Vector Rect Roundness").setValue(round);
  var f = v.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(col); pr(l, "pos").setValue([x, y]); l.motionBlur = true; return l;
}
function txt(c, str, font, size, col, just, tracking) {
  var l = c.layers.addText(str), sp = l.property("ADBE Text Properties").property("ADBE Text Document"), td = sp.value;
  td.resetCharStyle(); td.resetParagraphStyle(); td.font = font; td.fontSize = size; td.applyFill = true; td.fillColor = col; td.applyStroke = false;
  td.justification = just || ParagraphJustification.LEFT_JUSTIFY; td.tracking = tracking || 0; sp.setValue(td);
  l.name = str.replace(/\n/g, " ").substr(0, 28); l.motionBlur = true; return l;
}
function outline(l, col, w) { var sp = l.property("ADBE Text Properties").property("ADBE Text Document"), td = sp.value; td.applyFill = false; td.applyStroke = true; td.strokeColor = col; td.strokeWidth = w; sp.setValue(td); }
// tipografia cinética (kit v5): letras sobem em cascata dentro da máscara + tracking que assenta
function line(c, str, font, size, col, x, y, tIn, tOut, just, tracking) {
  var l = txt(c, str, font, size, col, just, tracking); pr(l, "pos").setValue([x, y]);
  var r = l.sourceRectAtTime(tIn + 1, false), pad = Math.round(size * 0.22);
  maskRect(l, r.left - 80, r.top - pad, r.width + 160, r.height + pad * 2, 0);
  var an = l.property("ADBE Text Properties").property("ADBE Text Animators").addProperty("ADBE Text Animator");
  var sel = an.property("ADBE Text Selectors").addProperty("ADBE Text Selector"); var ap = an.property("ADBE Text Animator Properties");
  ap.addProperty("ADBE Text Position 3D").setValue([0, r.height + pad * 2, 0]);
  try { ap.addProperty("ADBE Text Rotation").setValue(16); } catch (e) {}
  var d = Math.min(0.6, 0.24 + str.length * 0.02);
  K(sel.property("ADBE Text Percent Start"), [[tIn, 0, 33, 12], [tIn + d, 100, 85, 33]]);
  var an2 = l.property("ADBE Text Properties").property("ADBE Text Animators").addProperty("ADBE Text Animator"); an2.property("ADBE Text Selectors").addProperty("ADBE Text Selector");
  try { var trk = an2.property("ADBE Text Animator Properties").addProperty("ADBE Text Tracking Amount"); K(trk, [[tIn, size * 0.3, 33, 10], [tIn + d + 0.3, 0, 90, 33]]); } catch (e) {}
  l.inPoint = Math.max(0, tIn - 0.05);
  if (tOut) { K(pr(l, "pos"), [[tOut, [x, y], 33, 75], [tOut + 0.24, [x, y - r.height * 1.4], 10, 33]]); K(pr(l, "op"), [[tOut + 0.08, 100], [tOut + 0.24, 0]]); l.outPoint = tOut + 0.28; }
  return l;
}
function chip(c, label, font, size, fg, bg, x, y, t, tOut, padX) {
  var tl = txt(c, label, font, size, fg, ParagraphJustification.CENTER_JUSTIFY, 30); var r = tl.sourceRectAtTime(t + 0.5, false); padX = padX || 22;
  var bw = r.width + padX * 2, bh = size * 1.3; var bgL = shapeRect(c, "chip-" + label.substr(0, 16), bw, bh, x, y, bg, 0);
  pr(tl, "pos").setValue([x, y - (r.top + r.height / 2)]); tl.moveBefore(bgL);
  K(pr(bgL, "scl"), [[t, [0, 100], 33, 10], [t + 0.28, [100, 100], 85, 33]]); K(pr(tl, "op"), [[t + 0.1, 0], [t + 0.22, 100]]);
  bgL.inPoint = t; tl.inPoint = t;
  if (tOut) { K(pr(bgL, "scl"), [[tOut, [100, 100], 33, 70], [tOut + 0.22, [0, 100], 10, 33]]); K(pr(tl, "op"), [[tOut, 100], [tOut + 0.1, 0]]); bgL.outPoint = tOut + 0.25; tl.outPoint = tOut + 0.25; }
  return { t: tl, b: bgL, w: bw };
}
function drawLine(c, x1, y1, x2, y2, col, w, t, d, tOut) {
  var l = c.layers.addShape(); l.name = "linha_desenha"; pr(l, "pos").setValue([0, 0]); pr(l, "anc").setValue([0, 0]);
  var g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"), v = g.property("ADBE Vectors Group");
  var p = v.addProperty("ADBE Vector Shape - Group"), s = new Shape(); s.vertices = [[x1, y1], [x2, y2]]; s.closed = false; p.property("ADBE Vector Shape").setValue(s);
  var st = v.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue(col); st.property("ADBE Vector Stroke Width").setValue(w);
  try { st.property("ADBE Vector Stroke Line Cap").setValue(2); } catch (e) {}
  var tp = v.addProperty("ADBE Vector Filter - Trim"); K(tp.property("ADBE Vector Trim End"), [[t, 0, 33, 10], [t + (d || 0.4), 100, 88, 33]]);
  l.inPoint = t; if (tOut) l.outPoint = tOut; return l;
}
function blockWipe(c, t, col, dir) {
  var b = shapeRect(c, "wipe_bloco", 1400, 2400, 540, 960, col, 0); pr(b, "rot").setValue(-8 * (dir || 1)); var off = (dir || 1) * 1600;
  K(pr(b, "pos"), [[t, [540 - off, 960], 33, 8], [t + 0.2, [540, 960], 55, 55], [t + 0.42, [540 + off, 960], 10, 33]]); b.inPoint = t; b.outPoint = t + 0.44; return b;
}
function marquee(c, str, font, size, col, y, t0, t1, x0, x1, op) {
  var m = txt(c, str, font, size, col, ParagraphJustification.LEFT_JUSTIFY, 20); outline(m, col, 3);
  K(pr(m, "pos"), [[t0, [x0, y]], [t1, [x1, y]]]); pr(m, "op").setValue(op); m.inPoint = t0; m.outPoint = t1; m.name = "faixa_" + str.substr(0, 12); return m;
}
function slider(l, name, v) { var e = l.property("ADBE Effect Parade").addProperty("ADBE Slider Control"); e.name = name; e.property(1).setValue(v); return e.property(1); }
function wavePath(c, name, ctrl, closed, yOff, ampMul, phase) {
  var l = c.layers.addShape(); l.name = name; pr(l, "pos").setValue([0, 0]); pr(l, "anc").setValue([0, 0]);
  var g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"), v = g.property("ADBE Vectors Group");
  var p = v.addProperty("ADBE Vector Shape - Group");
  p.property("ADBE Vector Shape").expression =
    'var c=thisComp.layer("' + ctrl + '");var A=c.effect("Amplitude")(1)*' + ampMul + ';var Y=c.effect("Nivel Y")(1)+' + yOff + ';var L=c.effect("Comprimento")(1);var S=c.effect("Velocidade")(1);' +
    'var pts=[];var n=40;for(var i=0;i<=n;i++){var x=-80+i*(1240/n);pts.push([x,Y+A*Math.sin(2*Math.PI*x/L-time*S+' + phase + ')]);}' +
    (closed ? 'pts.push([1160,2200]);pts.push([-80,2200]);createPath(pts,[],[],true);' : 'createPath(pts,[],[],false);');
  return { l: l, v: v };
}
function addFill(v, col) { var f = v.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(col); return f; }
function addStroke(v, col, w) { var s = v.addProperty("ADBE Vector Graphic - Stroke"); s.property("ADBE Vector Stroke Color").setValue(col); s.property("ADBE Vector Stroke Width").setValue(w); return s; }
