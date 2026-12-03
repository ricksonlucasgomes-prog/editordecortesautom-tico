// ===== ESTILO EDITORIAL (referência: "edição dinâmica com motion design", Oswald Frame) =====
// Cenas de motion no meio do corte: fundo chapado (branco/preto/vermelho), silhueta do convidado (pela máscara),
// par tipográfico serifada itálica + condensada pesada, linha vermelha desenhando, zoom seco a cada frase,
// balanço de pêndulo, cards riscados e contador. Entra no main.jsx pelo gen.py quando a cfg tem "ed".
// cfg "ed": {"tint":30, "serif":"Georgia-Italic", "sans":"Anton-Regular", "scenes":[ {...}, ... ]}
// cena: {"t0":0,"t1":3.2,"bg":"black","sil":true,"silDx":170,"silDy":430,
//        "lines":[[t,"frase serifada","PALAVRA FORTE"],...], "cards":[[t,"RATO"],...], "strike":t,
//        "count":[t0,t1,0,900,"DIAS"], "wipe":1}
try {
var ED = D.ed, SERIF = ED.serif || "Georgia-Italic", SANS = ED.sans || F.head;
var EC = { white: hex("#F4F1EA"), black: hex("#0B0B0B"), red: C.red };
if (ED.tint) { try { var tn = fx(v, "ADBE Tint", { "ADBE Tint-0003": ED.tint }); } catch (er) { log("tint " + er); } }
function holdKeys(p, keys) { for (var i = 0; i < keys.length; i++) p.setValueAtTime(keys[i][0], keys[i][1]);
  for (var j = 1; j <= p.numKeys; j++) try { p.setInterpolationTypeAtKey(j, KeyframeInterpolationType.HOLD); } catch (er) {} }
for (var si = 0; si < ED.scenes.length; si++) { var S = ED.scenes[si], t0 = S.t0, t1 = S.t1;
  var bgc = S.bg == "white" && ED.paper ? hex(ED.paper) : (EC[S.bg] || EC.white), ink = S.bg == "white" ? EC.black : EC.white, acc = S.bg == "red" ? EC.white : EC.red;
  var silc = S.bg == "black" ? hex("#2A2A2A") : (S.bg == "red" ? hex("#160505") : EC.black);
  // fundo chapado com grão e vinheta
  var bgL = c.layers.addSolid(bgc, "ED fundo " + t0, W, H, 1, DUR); bgL.inPoint = t0; bgL.outPoint = t1;
  try { fx(bgL, "ADBE Noise2", { "ADBE Noise2-0001": 7 }); } catch (er) {}
  fx(bgL, "CC Vignette", { "CS Vignette-0001": S.bg == "white" ? 22 : 40 });
  var top = bgL;
  if (ED.paperTexture !== false && S.bg == "white") { var ptx = c.layers.addSolid(EC.black, "ED papel textura " + t0, W, H, 1, DUR); ptx.inPoint = t0; ptx.outPoint = t1; ptx.blendingMode = BlendingMode.MULTIPLY; pr(ptx, "op").setValue(14);
    try { fx(ptx, "ADBE Fractal Noise", { "ADBE Fractal Noise-0008": 280 }); } catch (er) { log("papel " + er); } ptx.moveBefore(bgL); top = ptx; }
  if (S.grid) { // papel com grade (linhas finas a cada 90 px)
    var gL = c.layers.addShape(); gL.name = "ED grade " + t0; pr(gL, "pos").setValue([0, 0]); pr(gL, "anc").setValue([0, 0]);
    var gG = gL.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
    for (var gx = 0; gx <= W; gx += 90) { var gp = gG.addProperty("ADBE Vector Shape - Group"), gs = new Shape(); gs.vertices = [[gx, 0], [gx, H]]; gs.closed = false; gp.property("ADBE Vector Shape").setValue(gs); }
    for (var gy = 0; gy <= H; gy += 90) { var gp2 = gG.addProperty("ADBE Vector Shape - Group"), gs2 = new Shape(); gs2.vertices = [[0, gy], [W, gy]]; gs2.closed = false; gp2.property("ADBE Vector Shape").setValue(gs2); }
    var gst = gG.addProperty("ADBE Vector Graphic - Stroke"); gst.property("ADBE Vector Stroke Color").setValue(S.bg == "white" ? EC.black : EC.white); gst.property("ADBE Vector Stroke Width").setValue(2);
    pr(gL, "op").setValue(S.bg == "white" ? 10 : 8); gL.inPoint = t0; gL.outPoint = t1; gL.moveBefore(bgL); top = gL; }
  // silhueta do convidado: cópia do vídeo pintada (Fill) com a máscara da pessoa como fosco; sombra = máscara desfocada
  var mf = D.epDir + (D.maskDir || "Recursos/Mascaras/") + "mask_" + (t0 < 10 ? "0" : "") + t0.toFixed(2) + ".mp4";
  if (S.sil !== false && !new File(mf).exists) log("ED cena " + t0 + ": sem recorte ainda (" + mf + "), silhueta pulada");
  if (S.sil !== false && new File(mf).exists) {
    var ctl = c.layers.addNull(DUR); ctl.name = "ED pendulo " + t0; ctl.inPoint = t0; ctl.outPoint = t1; ctl.enabled = false;
    var dx = S.silDx == null ? 170 : S.silDx, dy = S.silDy == null ? 430 : S.silDy;
    pr(ctl, "pos").setValue([540 + dx, 1920]);
    var made = [];
    for (var pass = 0; pass < 2; pass++) { // 0 = sombra, 1 = silhueta
      var pc = v.duplicate(); pc.name = pass ? "ED silhueta " + t0 : "ED sombra " + t0; pc.inPoint = t0; pc.outPoint = t1;
      pr(pc, "scl").expression = ""; pr(pc, "pos").expression = ""; pr(pc, "scl").setValue([100, 100]); pr(pc, "pos").setValue([540 + dx, 960 + dy]);
      while (pc.property("ADBE Effect Parade").numProperties > 0) pc.property("ADBE Effect Parade").property(1).remove();
      fx(pc, "ADBE Fill", { "ADBE Fill-0002": pass ? silc : EC.black });
      var mk = c.layers.add(imp(mf, fMedia)); mk.name = (pass ? "ED mascara " : "ED mascara sombra ") + t0; mk.startTime = t0; mk.inPoint = t0; mk.outPoint = t1;
      try { mk.audioEnabled = false; } catch (er) {} pr(mk, "pos").setValue([540 + dx + (pass ? 0 : 26), 960 + dy + (pass ? 0 : 18)]);
      if (!pass) { fx(mk, "ADBE Gaussian Blur 2", { "ADBE Gaussian Blur 2-0001": 45, "ADBE Gaussian Blur 2-0003": 1 }); pr(pc, "op").setValue(S.bg == "white" ? 30 : 55); pr(pc, "pos").setValue([540 + dx + 26, 960 + dy + 18]); }
      pc.moveBefore(top); mk.moveBefore(pc);
      try { pc.setTrackMatte(mk, TrackMatteType.LUMA); } catch (er) { pc.trackMatteType = TrackMatteType.LUMA; }
      pc.parent = ctl; mk.parent = ctl; top = pc; made.push(pc); }
    // pêndulo leve + zoom seco (degraus de escala em cada frase nova)
    pr(ctl, "rot").expression = "1.6*Math.sin((time-" + t0 + ")*1.7)";
    var zk = [[t0, [100, 100]]]; if (S.lines) for (var z = 1; z < S.lines.length; z++) zk.push([S.lines[z][0], [100 + z * (S.zoomStep || 5), 100 + z * (S.zoomStep || 5)]]);
    holdKeys(pr(ctl, "scl"), zk);
  }
  // par tipográfico: serifada itálica pequena + condensada pesada grande, cada uma na hora da fala
  if (S.lines) for (var li = 0; li < S.lines.length; li++) { var Lp = S.lines[li], ta = Lp[0], te = li + 1 < S.lines.length ? S.lines[li + 1][0] : t1;
    var yTop = S.textY || 330;
    var a = txt(c, Lp[1], SERIF, 92, ink, CJ, 0); a.name = "ED serif " + Lp[1].substr(0, 16); a.inPoint = ta; a.outPoint = te;
    var ra = a.sourceRectAtTime(ta + 0.3, false), sa = Math.min(100, 940 / ra.width * 100); pr(a, "scl").setValue([sa, sa]);
    var ya = yTop - (ra.top + ra.height / 2) * sa / 100;
    K(pr(a, "pos"), [[ta, [460, ya], 0, 85], [ta + 0.35, [540, ya], 85, 0]]); K(pr(a, "op"), [[ta, 0], [ta + 0.2, 100]]);
    if (Lp[2]) { var tb = Lp[3] != null ? Lp[3] : ta + 0.25;
      var isTag = Lp[4] == "tag", bcol = isTag ? (S.bg == "white" ? EC.white : EC.black) : (Lp[4] && Lp[4].charAt(0) == "#" ? hex(Lp[4]) : acc);
      var b = txt(c, Lp[2], SANS, 230, bcol, CJ, 0); b.name = "ED sans " + Lp[2].substr(0, 16); b.inPoint = tb; b.outPoint = te; b.motionBlur = true;
      var rb = b.sourceRectAtTime(tb + 0.3, false), sb = Math.min(100, (isTag ? 860 : 960) / rb.width * 100);
      if (Lp[4] && Lp[4].charAt(0) == "#") { var bgw = fx(b, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 220, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 60 }); try { bgw.property("ADBE Drop Shadow-0001").setValue(bcol); } catch (er) {} }
      var yb = yTop + (ra.height * sa / 100) / 2 + (isTag ? 60 : 30) + (rb.height * sb / 100) / 2; // etiqueta tem caixa com 25 px de folga: afasta mais da frase de cima
      pr(b, "pos").setValue([540, yb - (rb.top + rb.height / 2) * sb / 100]);
      K(pr(b, "scl"), [[tb, [sb * 1.35, sb * 1.35], 0, 90], [tb + 0.28, [sb, sb], 90, 0], [te, [sb * 1.04, sb * 1.04]]]);
      K(pr(b, "op"), [[tb, 0], [tb + 0.12, 100]]);
      try { var an = b.property("ADBE Text Properties").property("ADBE Text Animators").addProperty("ADBE Text Animator"); an.property("ADBE Text Selectors").addProperty("ADBE Text Selector");
        K(an.property("ADBE Text Animator Properties").addProperty("ADBE Text Tracking Amount"), [[tb, 60, 0, 90], [tb + 0.4, 0, 90, 0]]); } catch (er) {}
      if (isTag) { // etiqueta: caixa chapada atrás da palavra (preta no papel branco, branca no preto)
        var tbx = shapeRect(c, "ED etiqueta " + Lp[2].substr(0, 12), rb.width * sb / 100 + 70, rb.height * sb / 100 + 50, 540, yb, S.bg == "white" ? EC.black : EC.white, 10);
        tbx.inPoint = tb; tbx.outPoint = te; tbx.moveAfter(b);
        K(pr(tbx, "scl"), [[tb, [0, 100], 0, 90], [tb + 0.22, [100, 100], 90, 0], [te, [104, 104]]]); fx(tbx, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 120, "ADBE Drop Shadow-0004": 10, "ADBE Drop Shadow-0005": 30 }); }
      else { var ly = yb + (rb.height * sb / 100) / 2 + 26;
      var dl = drawLine(c, -40, ly, 1120, ly, acc, 10, tb + 0.08, 0.45, te); dl.name = "ED linha " + t0; dl.moveAfter(b); }
    }
  }
  // cards que entram com a fala e depois são riscados
  if (S.cards) { var xs = [200, 540, 880];
    for (var ci = 0; ci < S.cards.length; ci++) { var Cd = S.cards[ci], ct = Cd[0], cx = xs[ci % 3], cy = S.cardY || 1180;
      var cb = shapeRect(c, "ED card " + Cd[1], 300, 400, cx, cy, S.bg == "white" ? EC.black : EC.white, 34); cb.inPoint = ct; cb.outPoint = t1;
      var cl = txt(c, Cd[1], SANS, 96, S.bg == "white" ? EC.white : EC.black, CJ, 0); cl.inPoint = ct; cl.outPoint = t1; cl.parent = cb;
      var rc = cl.sourceRectAtTime(ct + 0.3, false), sc = Math.min(100, 260 / rc.width * 100); pr(cl, "scl").setValue([sc, sc]); pr(cl, "pos").setValue([0, -(rc.top + rc.height / 2) * sc / 100]);
      K(pr(cb, "pos"), [[ct, [cx, cy + 420], 0, 90], [ct + 0.32, [cx, cy], 90, 0]]); K(pr(cb, "rot"), [[ct, ci % 2 ? 12 : -12, 0, 90], [ct + 0.32, ci % 2 ? 2 : -2, 90, 0]]);
      pr(cb, "pos").expression = "value + [0, 10*Math.sin((time+" + ci + ")*1.9)]";
      fx(cb, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 150, "ADBE Drop Shadow-0004": 14, "ADBE Drop Shadow-0005": 40 });
      if (S.strike) K(pr(cb, "op"), [[S.strike + 0.3, 100], [S.strike + 0.6, 45]]); }
    if (S.strike) { var sy = S.cardY || 1180; var sl2 = drawLine(c, 20, sy + 60, 1060, sy - 60, EC.red, 22, S.strike, 0.4, t1); sl2.name = "ED risco"; } }
  // contador (número contando enquanto é falado)
  if (S.count) { var Q = S.count, q0 = Q[0], q1 = Q[1];
    var ql = txt(c, "0", SANS, 330, acc, CJ, 0); ql.name = "ED contador"; ql.inPoint = q0 - 0.1; ql.outPoint = t1;
    ql.property("ADBE Text Properties").property("ADBE Text Document").expression = 'Math.round(ease(time,' + q0 + ',' + q1 + ',' + Q[2] + ',' + Q[3] + ')) + " ' + (Q[4] || "") + '"';
    pr(ql, "pos").setValue([540, S.countY || 1300]);
    var rq = ql.sourceRectAtTime(q1 + 0.2, false), m = Math.min(1, 900 / (rq.width * 1.16)); // número final (com o pulo de 116%) cabe na tela
    K(pr(ql, "scl"), [[q0 - 0.1, [60 * m, 60 * m], 0, 90], [q0 + 0.2, [100 * m, 100 * m], 90, 0], [q1, [100 * m, 100 * m], 0, 90], [q1 + 0.12, [116 * m, 116 * m], 90, 60], [q1 + 0.3, [106 * m, 106 * m], 60, 0]]);
    fx(ql, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 120, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 40 }); }
  if (S.wipe) blockWipe(c, t0 - 0.21, S.wipe == 2 ? EC.black : EC.red, si % 2 ? -1 : 1);
}
} catch (err) { log("ERRO editorial linha " + err.line + ": " + err.toString()); }
