// ===== EDIÇÃO DINÂMICA (referências Finch e Marcos Paulo; estudo em D:\Kit Cortes\referencias\ESTUDO_EDICAO_DINAMICA.md) =====
// Entra pelo gen.py quando a cfg tem "dyn" (depois do editorial, antes do flash/áudio). Peças:
//  grade  : cor de cinema (calor soft light + vinheta + grão)                       "grade": true | false, "warm": 14
//  cam    : câmera viva (troca de enquadramento a cada 1-2 s + empurrão lento)     "cam": true | [[t, escala, dx], ...], "camY": 560, "push": 0.025
//  imp    : legenda de impacto 2 linhas (branca + cor), palavra por palavra       "imp": [[t1, "LINHA 1", t2, "LINHA 2", tFim, y], ...]
//  rings  : elipse/pílula desenhada em volta de um texto da tela ou de coordenadas "rings": [[t, "TEXTO" | [x,y,w,h], tFim, "ellipse"|"pill", "#cor"], ...]
//  arrows : seta curva desenhada + rótulo                                          "arrows": [[t, x1,y1, x2,y2, curva, tFim, "RÓTULO"], ...]
//  tl     : linha do tempo desenhando                                              "tl": [[t, y, ["1941","1944"], tFim, x0, x1], ...]
//  trans  : transições                                                             "trans": [[t, "ink"|"circle"|"light"|"glitch", "#cor"], ...]
//  imp    : 7º item opcional = cor da 2ª linha ("#FF3B30")
//  arrows : 9º item = rótulo na PONTA da seta (embaixo); 10º = tamanho do rótulo do começo
//  objs   : PNG (de Recursos/Broll/) que surge com pulo e brilho                   "objs": [[t0, t1, "IG01/obj/x.png", x, y, largura, {opções}], ...]
//           opções: "swap": [t, "outro.png"] (troca com estouro), "crack": t (racha), "spin": true (moeda girando até o crack),
//                   "fall": t (cai girando até t1), "from": [x, y] (entra voando de), "pulse": true, "glow": "#cor", "bob": 14
//  stamps : carimbo que bate                                                       "stamps": [[t0, t1, "HACKEADO", x, y, rotação, "#cor"], ...]
//  list   : lista com X por linha sobre a pessoa desfocada (esconde a legenda)    "list": [[t0, t1, "TÍTULO", [[t, "ITEM"], ...]], ...]
//  labels : etiqueta "tag" (caixa branca) ou "pill" (pílula desenhada)            "labels": [[t0, t1, "TEXTO", x, y, "tag"|"pill", esconderLegenda], ...]
// Cenas "ed" (editorial.jsx): "grid": true = papel com grade; linha [t, "serif", "FORTE", tb, "tag"|"#cor"] = etiqueta ou cor própria com brilho.
try {
var DY = D.dyn, ACC = DY.acc ? hex(DY.acc) : C.red, WH = hex("#F4F1EA"), BK = hex("#0B0B0B");
function vecLayer(name) { var l = c.layers.addShape(); l.name = name; pr(l, "pos").setValue([0, 0]); pr(l, "anc").setValue([0, 0]);
  var g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"); return { l: l, v: g.property("ADBE Vectors Group") }; }
function strokeOf(v, col, w) { var st = v.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue(col); st.property("ADBE Vector Stroke Width").setValue(w);
  try { st.property("ADBE Vector Stroke Line Cap").setValue(2); st.property("ADBE Vector Stroke Line Join").setValue(2); } catch (e) {} return st; }
function trimIn(v, t, d, off) { var tp = v.addProperty("ADBE Vector Filter - Trim"); if (off) tp.property("ADBE Vector Trim Offset").setValue(off);
  K(tp.property("ADBE Vector Trim End"), [[t, 0, 33, 10], [t + d, 100, 88, 33]]); return tp; }
function shadowOf(l, op, dist, soft) { fx(l, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": op, "ADBE Drop Shadow-0004": dist, "ADBE Drop Shadow-0005": soft }); }
// palavras entram uma a uma: escala 150 -> 100 e opacidade, a cada "gap" segundos
function wordPop(l, t, gap) { var an = l.property("ADBE Text Properties").property("ADBE Text Animators").addProperty("ADBE Text Animator"); an.name = "palavra_entra";
  var e = an.property("ADBE Text Selectors").addProperty("ADBE Text Expressible Selector"); try { e.property("ADBE Text Range Type2").setValue(3); } catch (er) {}
  e.property("ADBE Text Expressible Amount").expression = 'var t=' + t + '+(textIndex-1)*' + (gap || 0.16) + ';linear(time,t,t+0.12,100,0);';
  var ap = an.property("ADBE Text Animator Properties"); ap.addProperty("ADBE Text Opacity").setValue(0); ap.addProperty("ADBE Text Scale 3D").setValue([150, 150, 100]);
  try { e.property("ADBE Text Range Shape").setValue(1); } catch (er) {} }
// caixa de um texto da tela num instante (centro e tamanho em pixels da comp)
function boxOf(l, t) { var r = l.sourceRectAtTime(t, false), p = pr(l, "pos").valueAtTime(t, false), s = pr(l, "scl").valueAtTime(t, false), a = pr(l, "anc").valueAtTime(t, false);
  if (l.parent) { var pp = pr(l.parent, "pos").valueAtTime(t, false), pa = pr(l.parent, "anc").valueAtTime(t, false); p = [p[0] + pp[0] - pa[0], p[1] + pp[1] - pa[1]]; }
  return { x: p[0] + (r.left + r.width / 2 - a[0]) * s[0] / 100, y: p[1] + (r.top + r.height / 2 - a[1]) * s[1] / 100, w: r.width * s[0] / 100, h: r.height * s[1] / 100 }; }
function findText(str, t) { for (var i = 1; i <= c.numLayers; i++) { var l = c.layer(i); if (!(l instanceof TextLayer) || l.inPoint > t + 0.05 || l.outPoint <= t) continue;
  try { var s = l.property("ADBE Text Properties").property("ADBE Text Document").value.text.replace(/[\r\n]+/g, " "); if (s == str) return l; } catch (er) {} } return null; }

// ---------- cor de cinema ----------
// "grade": "pro" = split toning (Tritone), contraste, saturação, brilho nos realces (Glow) e grão de filme (Add Grain); true = versão simples (calor + vinheta)
if (DY.grade === "pro") {
  var gw = c.layers.addSolid(BK, "DYN calor", W, H, 1, DUR); gw.adjustmentLayer = true; gw.moveBefore(v);
  try { var tri = fx(gw, "ADBE Tritone"); tri.property("ADBE Tritone-0001").setValue(hex(DY.hi || "#FFF0DC")); tri.property("ADBE Tritone-0002").setValue(hex(DY.mid || "#A8754E")); tri.property("ADBE Tritone-0003").setValue(hex(DY.lo || "#0C2530")); tri.property("ADBE Tritone-0004").setValue(DY.triBlend || 84); } catch (er) { log("tritone " + er); }
  try { fx(gw, "ADBE Brightness & Contrast 2", { "ADBE Brightness & Contrast 2-0002": DY.contrast || 10 }); } catch (er) { log("contraste " + er); }
  try { fx(gw, "ADBE Color Balance (HLS)", { "ADBE Color Balance (HLS)-0003": DY.sat || -8 }); } catch (er) { log("saturacao " + er); }
  var gg = c.layers.addSolid(BK, "DYN brilho realces", W, H, 1, DUR); gg.adjustmentLayer = true; gg.moveBefore(gw);
  try { fx(gg, "ADBE Glo2", { "ADBE Glo2-0002": 78, "ADBE Glo2-0003": 40, "ADBE Glo2-0004": 0.35 }); } catch (er) { log("glow " + er); gg.remove(); gg = gw; }
  var gf = c.layers.addSolid(BK, "DYN grao de filme", W, H, 1, DUR); gf.adjustmentLayer = true; gf.moveBefore(gg); pr(gf, "op").setValue(DY.grainOp || 45);
  try { var gim = fx(gf, "VISINF Grain Implant"); try { gim.property(1).setValue(3); } catch (e3) { log("grao modo " + e3); } } /* 3 = Final Output: o padrao "Preview" desenha um quadrado no centro e sai no render */ catch (er) { log("grao " + er); try { fx(gf, "ADBE Noise2", { "ADBE Noise2-0001": 5 }); } catch (e2) {} }
  var gv = c.layers.addSolid(BK, "DYN vinheta e grao", W, H, 1, DUR); gv.adjustmentLayer = true; gv.moveBefore(gf);
  fx(gv, "CC Vignette", { "CS Vignette-0001": DY.vig || 40 });
} else if (DY.grade !== false) {
  var gw = c.layers.addSolid(hex("#FF8A3D"), "DYN calor", W, H, 1, DUR); gw.blendingMode = BlendingMode.SOFT_LIGHT; pr(gw, "op").setValue(DY.warm || 14); gw.moveBefore(v);
  var gv = c.layers.addSolid(BK, "DYN vinheta e grao", W, H, 1, DUR); gv.adjustmentLayer = true; gv.moveBefore(gw);
  fx(gv, "CC Vignette", { "CS Vignette-0001": DY.vig || 45 }); try { fx(gv, "ADBE Noise2", { "ADBE Noise2-0001": DY.grain || 5 }); } catch (er) {}
}
// ---------- faixa de contexto fixa no topo (quem rola o feed entende o assunto em qualquer segundo) ----------
if (DY.ctx) { var CT = DY.ctx, ct0 = CT[0], ct1 = CT[1] || D.speechEnd, cy0 = CT[3] || 150;
  var cl = txt(c, CT[2], F.bold, CT[4] || 50, WH, CJ, 30); cl.name = "DYN contexto"; var rc = cl.sourceRectAtTime(ct0 + 0.5, false), sc0 = Math.min(100, 980 / (rc.width + 56) * 100);
  var cbg = shapeRect(c, "DYN contexto fundo", rc.width + 56, rc.height + 30, 540, cy0, ACC, 8); pr(cbg, "scl").setValue([sc0, sc0]);
  cl.parent = cbg; pr(cl, "pos").setValue([0, -(rc.top + rc.height / 2)]); pr(cl, "scl").setValue([100, 100]); cl.moveBefore(cbg);
  K(pr(cbg, "scl"), [[ct0, [0, sc0], 0, 90], [ct0 + 0.3, [sc0, sc0], 90, 0]]); K(pr(cl, "op"), [[ct0 + 0.15, 0], [ct0 + 0.3, 100]]);
  cbg.inPoint = ct0; cbg.outPoint = ct1; cl.inPoint = ct0; cl.outPoint = ct1; shadowOf(cbg, 140, 0, 24); }
// ---------- câmera viva ----------
if (DY.cam) {
  var ca = c.layers.addSolid(C.ink, "DYN camera viva", W, H, 1, DUR); ca.adjustmentLayer = true; ca.moveBefore(v);
  var tfm = fx(ca, "ADBE Geometry2"), cA = tfm.property("ADBE Geometry2-0001"), cP = tfm.property("ADBE Geometry2-0002"), cS = tfm.property("ADBE Geometry2-0003");
  var fy = DY.camY || 560; cA.setValue([540, fy]);
  var CL = [];
  if (DY.cam === true) { var pats = DY.camPats || [[100, 0], [118, 0], [112, -50], [126, 40], [106, 0], [120, -40]], tt = 0, pi = 0;
    while (tt < D.speechEnd) { CL.push([tt, pats[pi % pats.length][0], pats[pi % pats.length][1]]); tt += 1.25 + (pi % 3) * 0.35; pi++; } }
  else CL = DY.cam;
  var ce = DY.camEase; // camEase (s): troca de enquadramento com punch-in suave (com borrão de movimento) em vez de salto seco
  if (ce) {
    for (var i = 0; i < CL.length; i++) { var cy = fy + (CL[i][3] || 0);
      if (i > 0) { var pv = CL[i - 1]; cS.setValueAtTime(CL[i][0], pv[1]); cP.setValueAtTime(CL[i][0], [540 + pv[2], fy + (pv[3] || 0)]); }
      cS.setValueAtTime(CL[i][0] + (i > 0 ? ce : 0), CL[i][1]); cP.setValueAtTime(CL[i][0] + (i > 0 ? ce : 0), [540 + CL[i][2], cy]); }
    var ez1 = [new KeyframeEase(0, 75)];
    for (var j = 1; j <= cS.numKeys; j++) { try { cS.setTemporalEaseAtKey(j, ez1, ez1); cP.setTemporalEaseAtKey(j, ez1, ez1); } catch (er) {} }
    try { tfm.property("ADBE Geometry2-0009").setValue(false); tfm.property("ADBE Geometry2-0010").setValue(180); } catch (er) {}
    cS.expression = 'var P=' + (DY.push || 0.02) + ',n=numKeys,lo=key(1).time,i,f;for(i=1;i<=n;i+=2){if(key(i).time<=time)lo=key(i).time;}var ev=0;for(i=2;i<=n;i+=2){if(key(i).time>lo){ev=i;break;}}' +
      'if(ev&&ev<n&&time>=key(ev).time){var a=key(ev).time,b=key(ev+1).time;f=linear(time,a,b,1+P*(a-lo),1);}else f=1+P*Math.max(0,time-lo);value*f;';
    if (DY.handheld) cP.expression = 'wiggle(' + (DY.handheld[0] || 1.2) + ',' + (DY.handheld[1] || 2) + ');';
  } else {
  for (var i = 0; i < CL.length; i++) { cS.setValueAtTime(CL[i][0], CL[i][1]); cP.setValueAtTime(CL[i][0], [540 + CL[i][2], fy]); }
  for (var j = 1; j <= cS.numKeys; j++) { try { cS.setInterpolationTypeAtKey(j, KeyframeInterpolationType.HOLD); cP.setInterpolationTypeAtKey(j, KeyframeInterpolationType.HOLD); } catch (er) {} }
  cS.expression = 'var i=nearestKey(time).index;if(key(i).time>time&&i>1)i--;value*(1+' + (DY.push || 0.025) + '*Math.max(0,time-key(i).time));';
  }
}
// ---------- legenda de impacto (2 linhas) ----------
if (DY.imp) for (var i = 0; i < DY.imp.length; i++) { var I = DY.imp[i], te = I[4], yy = I[5] || 1380;
  var IF = DY.impFont || F.bold, l1 = txt(c, I[1], IF, DY.impFont ? 110 : 88, WH, CJ, DY.impFont ? 10 : 0), l2 = txt(c, I[3], IF, DY.impFont ? 190 : 136, I[6] ? hex(I[6]) : ACC, CJ, DY.impFont ? 10 : 0); l1.name = "DYN impacto " + I[1].substr(0, 14); l2.name = "DYN impacto " + I[3].substr(0, 14);
  var r1 = l1.sourceRectAtTime(te - 0.02, false), s1 = Math.min(100, 940 / r1.width * 100), r2 = l2.sourceRectAtTime(te - 0.02, false), s2 = Math.min(100, 980 / r2.width * 100);
  var h1 = r1.height * s1 / 100, h2 = r2.height * s2 / 100, top = yy - (h1 + 18 + h2) / 2;
  pr(l1, "scl").setValue([s1, s1]); pr(l2, "scl").setValue([s2, s2]);
  pr(l1, "pos").setValue([540, top + h1 / 2 - (r1.top + r1.height / 2) * s1 / 100]); pr(l2, "pos").setValue([540, top + h1 + 18 + h2 / 2 - (r2.top + r2.height / 2) * s2 / 100]);
  wordPop(l1, I[0], I[7] != null ? I[7] : 0.16); wordPop(l2, I[2], I[8] != null ? I[8] : 0.2); l1.inPoint = I[0]; l2.inPoint = I[2]; l1.outPoint = te; l2.outPoint = te;
  shadowOf(l1, 200, 0, 40); shadowOf(l2, 200, 0, 40); shadowOf(l2, 160, 6, 4);
  K(pr(l2, "scl"), [[I[2], [s2, s2], 0, 90], [te - 0.15, [s2 * 1.05, s2 * 1.05], 0, 0]]);
}
// ---------- elipse / pílula desenhada à mão ----------
if (DY.rings) for (var i = 0; i < DY.rings.length; i++) { var R = DY.rings[i], rt = R[0], bx;
  if (typeof R[1] == "string") { var tl0 = findText(R[1], rt); if (!tl0) { log("DYN elipse: texto nao achado " + R[1] + " em " + rt); continue; } bx = boxOf(tl0, Math.min(rt + 0.5, R[2] - 0.05)); }
  else bx = { x: R[1][0], y: R[1][1], w: R[1][2], h: R[1][3] };
  var kind = R[3] || "ellipse", vl = vecLayer("DYN " + kind + " " + rt), ww = bx.w + (kind == "pill" ? 70 : 150), hh = bx.h + (kind == "pill" ? 44 : 110);
  if (kind == "pill") { var rr = vl.v.addProperty("ADBE Vector Shape - Rect"); rr.property("ADBE Vector Rect Size").setValue([ww, hh]); rr.property("ADBE Vector Rect Roundness").setValue(hh / 2); }
  else { var el = vl.v.addProperty("ADBE Vector Shape - Ellipse"); el.property("ADBE Vector Ellipse Size").setValue([ww, hh]); }
  strokeOf(vl.v, R[4] ? hex(R[4]) : (kind == "pill" ? WH : ACC), kind == "pill" ? 7 : 10); trimIn(vl.v, rt, 0.42, -100);
  pr(vl.l, "pos").setValue([bx.x, bx.y]); pr(vl.l, "rot").setValue(kind == "pill" ? 0 : -3); vl.l.inPoint = rt; vl.l.outPoint = R[2];
  if (kind != "pill") K(pr(vl.l, "scl"), [[rt, [92, 92], 0, 80], [rt + 0.45, [100, 100], 80, 0]]);
  shadowOf(vl.l, 120, 0, 18);
}
// ---------- seta curva desenhada + rótulo ----------
if (DY.arrows) for (var i = 0; i < DY.arrows.length; i++) { var A = DY.arrows[i], at = A[0], x1 = A[1], y1 = A[2], x2 = A[3], y2 = A[4], bend = A[5] || 120, ae = A[6];
  var dx = x2 - x1, dy = y2 - y1, ln = Math.sqrt(dx * dx + dy * dy), nx = -dy / ln, ny = dx / ln, mx = (x1 + x2) / 2 + nx * bend, my = (y1 + y2) / 2 + ny * bend;
  var av = vecLayer("DYN seta " + at), sp = av.v.addProperty("ADBE Vector Shape - Group"), sh = new Shape();
  sh.vertices = [[x1, y1], [mx, my], [x2, y2]]; sh.inTangents = [[0, 0], [-dx * 0.25, -dy * 0.25], [0, 0]]; sh.outTangents = [[0, 0], [dx * 0.25, dy * 0.25], [0, 0]]; sh.closed = false;
  sp.property("ADBE Vector Shape").setValue(sh); strokeOf(av.v, ACC, 9); trimIn(av.v, at + 0.15, 0.4); av.l.inPoint = at; av.l.outPoint = ae;
  var ex = x2 - (mx + dx * 0.25), ey = y2 - (my + dy * 0.25), el2 = Math.sqrt(ex * ex + ey * ey); ex /= el2; ey /= el2;
  for (var s = -1; s <= 1; s += 2) { var ang = 0.55 * s, hx = x2 - 44 * (ex * Math.cos(ang) - ey * Math.sin(ang)), hy = y2 - 44 * (ex * Math.sin(ang) + ey * Math.cos(ang));
    var hd = drawLine(c, x2, y2, hx, hy, ACC, 9, at + 0.52, 0.12, ae); hd.name = "DYN seta ponta"; }
  if (A[8]) { var lbe = txt(c, A[8], F.bold, 70, WH, CJ, 0); lbe.name = "DYN rotulo fim " + A[8].substr(0, 14); var rle = lbe.sourceRectAtTime(at + 0.9, false), sle = Math.min(100, 900 / rle.width * 100);
    var lxe = Math.max(60 + rle.width * sle / 200, Math.min(1020 - rle.width * sle / 200, x2)); pr(lbe, "scl").setValue([sle, sle]); pr(lbe, "pos").setValue([lxe, y2 + 40 - rle.top * sle / 100]);
    wordPop(lbe, at + 0.6, 0.1); lbe.inPoint = at + 0.6; lbe.outPoint = ae; shadowOf(lbe, 200, 0, 36);
    var lbf = shapeRect(c, "DYN rotulo fim fundo", rle.width * sle / 100 + 44, rle.height * sle / 100 + 24, lxe, y2 + 40 + rle.height * sle / 200, BK, 10); pr(lbf, "op").setValue(70); lbf.moveAfter(lbe); lbf.inPoint = at + 0.6; lbf.outPoint = ae; }
  if (A[7]) { var lb = txt(c, A[7], F.bold, A[9] || 76, WH, CJ, 0); lb.name = "DYN rotulo " + A[7].substr(0, 14); var rl = lb.sourceRectAtTime(at + 0.3, false), sl = Math.min(100, 520 / rl.width * 100);
    var lx = Math.max(60 + rl.width * sl / 200, Math.min(1020 - rl.width * sl / 200, x1)), ly = y1 - 30 - (rl.top + rl.height) * sl / 100;
    pr(lb, "scl").setValue([sl, sl]); pr(lb, "pos").setValue([lx, ly]); wordPop(lb, at, 0.12); lb.inPoint = at; lb.outPoint = ae; shadowOf(lb, 200, 0, 36);
    var lbb = shapeRect(c, "DYN rotulo fundo", rl.width * sl / 100 + 44, rl.height * sl / 100 + 26, lx, ly + (rl.top + rl.height / 2) * sl / 100, BK, 10); pr(lbb, "op").setValue(70); lbb.moveAfter(lb); lbb.inPoint = at; lbb.outPoint = ae; K(pr(lbb, "scl"), [[at, [0, 100], 0, 90], [at + 0.2, [100, 100], 90, 0]]); }
}
// ---------- linha do tempo desenhando ----------
if (DY.tl) for (var i = 0; i < DY.tl.length; i++) { var T = DY.tl[i], t0 = T[0], ty = T[1], labs = T[2], tEnd = T[3], x0 = T[4] || 150, x1 = T[5] || 930, n = labs.length, dd = 0.7;
  var base = drawLine(c, x0, ty, x1, ty, WH, 7, t0, dd, tEnd); base.name = "DYN linha do tempo";
  for (var k = 0; k < n; k++) { var xk = n > 1 ? x0 + (x1 - x0) * k / (n - 1) : (x0 + x1) / 2, tk = t0 + dd * (n > 1 ? k / (n - 1) : 0.5), last = k == n - 1;
    var tick = drawLine(c, xk, ty - 26, xk, ty + 26, last ? ACC : WH, 7, tk, 0.12, tEnd); tick.name = "DYN marco " + labs[k];
    var lt = txt(c, labs[k], F.bold, 62, last ? ACC : WH, CJ, 0); lt.name = "DYN rotulo " + labs[k]; var rk = lt.sourceRectAtTime(tk + 0.3, false);
    pr(lt, "pos").setValue([xk, ty - 52 - (rk.top + rk.height)]); K(pr(lt, "scl"), [[tk, [40, 40], 0, 90], [tk + 0.22, [100, 100], 90, 0]]); K(pr(lt, "op"), [[tk, 0], [tk + 0.1, 100]]);
    lt.inPoint = tk; lt.outPoint = tEnd; }
}
// ---------- objetos PNG que surgem, se transformam e saem ----------
function impOnce(path) { var ff = new File(path); for (var ii = 1; ii <= P.numItems; ii++) { var it = P.item(ii); try { if (it instanceof FootageItem && it.file && it.file.fsName == ff.fsName) return it; } catch (er) {} } return imp(path, fMedia); }
function burst(x, y, t, col, size) { var bv = vecLayer("DYN estouro " + t), be = bv.v.addProperty("ADBE Vector Shape - Ellipse"); be.property("ADBE Vector Ellipse Size").setValue([size, size]);
  strokeOf(bv.v, col, 16); pr(bv.l, "pos").setValue([x, y]); K(pr(bv.l, "scl"), [[t, [30, 30], 0, 90], [t + 0.35, [190, 190], 90, 0]]); K(pr(bv.l, "op"), [[t, 100], [t + 0.35, 0]]);
  bv.l.inPoint = t; bv.l.outPoint = t + 0.36; shadowOf(bv.l, 160, 0, 30); return bv.l; }
function glowOf(l, col, op) { var g = fx(l, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": op || 150, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 70 }); try { g.property("ADBE Drop Shadow-0001").setValue(col); } catch (er) {} }
function objLayer(file, t0, t1, x, y, w, O, first) {
  // entradas: "pop" (padrão), "drop" (cai de cima e quica), "flip" (vira de lado), "slide" (vem de O.from), "scan" (passeia por O.scan [[t,x,y],...])
  // saídas: "fly" (padrão: sai voando girando), "pop" (encolhe), "fall" (O.fall: cai girando), swap (troca por outro PNG)
  var src = impOnce(D.epDir + "Recursos/Broll/" + file), L = c.layers.add(src); L.name = "DYN objeto " + file;
  if (/\.(mov|mp4|avi)$/i.test(file)) L.startTime = t0; // clipe 3D do Blender (blender_obj3d.py): o quadro 0 do clipe cai em t0
  L.inPoint = t0; L.outPoint = t1; L.motionBlur = true;
  var s = w / src.width * 100, en = first ? (O.enter || (O.from ? "slide" : "pop")) : "pop", ex = O.outKind == "swap" ? "swap" : (O.fall ? "fall" : (O.exit || "fly")), side = x > 540 ? 1 : -1;
  var sk = [];
  if (en == "pop") sk.push([t0, [0, 0], 0, 90], [t0 + 0.16, [s * (first ? 1.18 : 1.35), s * (first ? 1.18 : 1.35)], 90, 60], [t0 + 0.28, [s, s], 60, 0]);
  else if (en == "flip") sk.push([t0, [0, s], 0, 85], [t0 + 0.3, [s, s], 85, 0]);
  else if (en == "drop") sk.push([t0, [s * 0.9, s * 1.12]], [t0 + 0.3, [s * 1.12, s * 0.86], 0, 60], [t0 + 0.44, [s, s], 60, 0]);
  else sk.push([t0, [s, s]]);
  if (ex == "swap") sk.push([t1 - 0.08, [s * 1.12, s * 1.12]], [t1, [s * 0.5, s * 0.5]]);
  else if (ex == "pop") sk.push([t1 - 0.18, [s * 1.06, s * 1.06], 0, 90], [t1, [0, 0], 90, 0]);
  else if (ex == "fly") sk.push([t1 - 0.26, [s, s]], [t1, [s * 0.75, s * 0.75]]);
  K(pr(L, "scl"), sk);
  var pk = [], lx = x, ly = y;
  if (en == "drop") pk.push([t0, [x, y - 900], 0, 0], [t0 + 0.3, [x, y], 0, 0], [t0 + 0.42, [x, y - 55], 0, 80], [t0 + 0.56, [x, y], 80, 0]);
  else if (en == "slide") pk.push([t0, O.from, 0, 80], [t0 + 0.45, [x, y], 80, 0]);
  else if (en == "scan" && O.scan) { pk.push([t0, [x, y]]); for (var sc = 0; sc < O.scan.length; sc++) { pk.push([O.scan[sc][0], [O.scan[sc][1], O.scan[sc][2]], 60, 60]); lx = O.scan[sc][1]; ly = O.scan[sc][2]; } }
  else pk.push([t0, [x, y]]);
  if (ex == "fall") pk.push([O.fall, [lx, ly], 0, 0], [t1, [lx + 180, ly + 1100], 40, 0]);
  else if (ex == "fly") pk.push([t1 - 0.26, [lx, ly], 0, 40], [t1, [lx + side * 700, ly - 650], 40, 0]);
  if (pk.length > 1) K(pr(L, "pos"), pk); else pr(L, "pos").setValue(pk[0][1]);
  var rk = [];
  if (en == "pop") rk.push([t0, first ? -18 : 14, 0, 90], [t0 + 0.28, 0, 90, 0]); else if (en == "drop") rk.push([t0, side * 8], [t0 + 0.3, 0]); else rk.push([t0, 0]);
  if (ex == "fall") rk.push([O.fall, 0, 0, 0], [t1, 50, 40, 0]); else if (ex == "fly") rk.push([t1 - 0.26, 0, 0, 40], [t1, side * 40, 40, 0]);
  if (rk.length > 1) K(pr(L, "rot"), rk);
  pr(L, "pos").expression = "value+[0," + (O.bob == null ? 14 : O.bob) + "*Math.sin((time-" + t0 + ")*2.4)]";
  if (ex != "fall") pr(L, "rot").expression = "value+3*Math.sin((time-" + t0 + ")*1.8)";
  if (O.pulse) pr(L, "scl").expression = "value*(1+0.07*Math.sin((time-" + t0 + ")*9))";
  if (O.spin && first) { var spEnd = O.crack || t1, nT = Math.max(1, Math.round((spEnd - t0) / 0.9)), om = 2 * Math.PI * nT / (spEnd - t0);
    pr(L, "scl").expression = "var k=time<" + spEnd + "?Math.cos((time-" + t0 + ")*" + om + "):1;[value[0]*k,value[1]]"; }
  K(pr(L, "op"), [[t0, 0], [t0 + 0.06, 100]]);
  if (O.glow !== false) glowOf(L, O.glow ? hex(O.glow) : WH); shadowOf(L, 170, 18, 45); return L; }
if (DY.objs) for (var i = 0; i < DY.objs.length; i++) { var O = DY.objs[i], o0 = O[0], o1 = O[1], ox = O[3], oy = O[4], ow = O[5], OP = O[6] || {};
  try { if (typeof O[2] != "string") throw new Error("objs: formato e [t0, t1, arquivo, x, y, largura, {opcoes}]");
  if (OP.swap) { OP.outKind = "swap"; objLayer(O[2], o0, OP.swap[0], ox, oy, ow, OP, true); OP.outKind = ""; objLayer(OP.swap[1], OP.swap[0], o1, ox, oy, ow, { glow: OP.swapGlow || false, bob: OP.bob }, false);
    burst(ox, oy, OP.swap[0], OP.swapGlow ? hex(OP.swapGlow) : hex("#FF3B30"), ow * 0.9); }
  else objLayer(O[2], o0, o1, ox, oy, ow, OP, true);
  if (OP.burst) burst(ox, oy, OP.burst, hex(OP.burstColor || "#FF3B30"), ow * 0.9);
  if (OP.focus) { var fo2 = c.layers.addSolid(BK, "DYN foco " + o0, W, H, 1, DUR); fo2.adjustmentLayer = true; fo2.moveBefore(v); fo2.inPoint = o0; fo2.outPoint = o1;
    var gb2 = fx(fo2, "ADBE Gaussian Blur 2", { "ADBE Gaussian Blur 2-0003": 1 }); K(gb2.property("ADBE Gaussian Blur 2-0001"), [[o0, 0], [o0 + 0.3, OP.focus], [o1 - 0.3, OP.focus], [o1, 0]]); }
  if (OP.crack) { var cr = OP.crack, cv2 = vecLayer("DYN rachadura " + cr), cpth = cv2.v.addProperty("ADBE Vector Shape - Group"), csh = new Shape(), q = ow;
    csh.vertices = [[ox - 0.04 * q, oy - 0.46 * q], [ox + 0.07 * q, oy - 0.22 * q], [ox - 0.07 * q, oy - 0.02 * q], [ox + 0.09 * q, oy + 0.17 * q], [ox - 0.03 * q, oy + 0.46 * q]]; csh.closed = false;
    cpth.property("ADBE Vector Shape").setValue(csh); strokeOf(cv2.v, hex("#1A0A00"), q * 0.045); trimIn(cv2.v, cr, 0.12);
    var cpth2 = cv2.v.addProperty("ADBE Vector Shape - Group"), csh2 = new Shape(); csh2.vertices = [[ox - 0.07 * q, oy - 0.02 * q], [ox - 0.25 * q, oy + 0.08 * q], [ox - 0.38 * q, oy + 0.02 * q]]; csh2.closed = false; cpth2.property("ADBE Vector Shape").setValue(csh2);
    pr(cv2.l, "pos").expression = "value+[0," + (OP.bob == null ? 14 : OP.bob) + "*Math.sin((time-" + o0 + ")*2.4)]"; cv2.l.inPoint = cr; cv2.l.outPoint = o1 - 0.27;
    burst(ox, oy, cr, hex("#FF3B30"), ow * 0.9); var rg = fx(cv2.l, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 230, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 22 }); try { rg.property("ADBE Drop Shadow-0001").setValue(hex("#FF3B30")); } catch (er) {} }
  } catch (er) { log("DYN objeto " + O[2] + " linha " + er.line + ": " + er); }
}
// ---------- carimbo (bate com escala e fica) ----------
if (DY.stamps) for (var i = 0; i < DY.stamps.length; i++) { var Sm = DY.stamps[i], st0 = Sm[0], st1 = Sm[1], scol = hex(Sm[6] || "#E3261F");
  try {
  var stl = txt(c, Sm[2], F.head, 170, scol, CJ, 20); stl.name = "DYN carimbo " + Sm[2]; var srr = stl.sourceRectAtTime(st0 + 0.3, false), sfit = Math.min(100, 860 / (srr.width + 80) * 100);
  var sbx = vecLayer("DYN carimbo moldura " + Sm[2]), srect = sbx.v.addProperty("ADBE Vector Shape - Rect"); srect.property("ADBE Vector Rect Size").setValue([srr.width + 80, srr.height + 56]); srect.property("ADBE Vector Rect Roundness").setValue(10);
  strokeOf(sbx.v, scol, 14); pr(sbx.l, "pos").setValue([Sm[3], Sm[4]]); stl.parent = sbx.l; pr(stl, "pos").setValue([0, -(srr.top + srr.height / 2)]); stl.moveBefore(sbx.l);
  pr(sbx.l, "rot").setValue(Sm[5] || -12);
  K(pr(sbx.l, "scl"), [[st0, [sfit * 3, sfit * 3], 0, 95], [st0 + 0.11, [sfit * 0.92, sfit * 0.92], 95, 50], [st0 + 0.2, [sfit, sfit], 50, 0]]);
  K(pr(sbx.l, "op"), [[st0, 0], [st0 + 0.05, 100], [st1 - 0.1, 100], [st1, 0]]); K(pr(stl, "op"), [[st0, 0], [st0 + 0.05, 92], [st1 - 0.1, 92], [st1, 0]]);
  sbx.l.inPoint = st0; sbx.l.outPoint = st1; stl.inPoint = st0; stl.outPoint = st1; shadowOf(sbx.l, 110, 2, 10); shadowOf(stl, 110, 2, 10);
  for (var rgk = 0; rgk < 2; rgk++) { var rl0 = rgk ? sbx.l : stl; try { fx(rl0, "ADBE Roughen Edges", { "ADBE Roughen Edges-0002": 3.5, "ADBE Roughen Edges-0005": 60 }); } catch (er) {}
  }
  pr(sbx.l, "rot").expression = "value+(time<" + (st0 + 0.25) + "?wiggle(30,2)-value:0)";
  } catch (er) { log("DYN carimbo linha " + er.line + ": " + er); }
}
// ---------- lista que marca X por linha (sobre a pessoa desfocada) ----------
if (DY.list) for (var i = 0; i < DY.list.length; i++) { var Ls = DY.list[i], ls0 = Ls[0], ls1 = Ls[1], rows = Ls[3];
  try {
  var lbl = c.layers.addSolid(BK, "DYN lista desfoque", W, H, 1, DUR); lbl.adjustmentLayer = true; lbl.inPoint = ls0; lbl.outPoint = ls1;
  fx(lbl, "ADBE Gaussian Blur 2", { "ADBE Gaussian Blur 2-0001": 45, "ADBE Gaussian Blur 2-0003": 1 }); K(pr(lbl, "op"), [[ls0, 0], [ls0 + 0.2, 100], [ls1 - 0.15, 100], [ls1, 0]]);
  var ldk = c.layers.addSolid(BK, "DYN lista escuro", W, H, 1, DUR); ldk.inPoint = ls0; ldk.outPoint = ls1; K(pr(ldk, "op"), [[ls0, 0], [ls0 + 0.2, 60], [ls1 - 0.15, 60], [ls1, 0]]);
  if (typeof cbg != "undefined" && cbg) { lbl.moveAfter(cbg); ldk.moveAfter(cbg); }
  var ltt = txt(c, Ls[2], F.bold, 84, ACC, CJ, 10); ltt.name = "DYN lista titulo"; pr(ltt, "pos").setValue([540, 560]); wordPop(ltt, ls0 + 0.05, 0.1); ltt.inPoint = ls0; ltt.outPoint = ls1; shadowOf(ltt, 200, 0, 30);
  for (var k = 0; k < rows.length; k++) { var rt0 = rows[k][0], ry = 780 + k * 200;
    var rl2 = txt(c, rows[k][1], F.head, Ls[4] || 120, WH, LJ, 20); rl2.name = "DYN lista " + rows[k][1]; var rr3 = rl2.sourceRectAtTime(rt0 + 0.3, false);
    var nx = rows[k][2] ? 290 : 160;
    if (rows[k][2]) { var tsrc = impOnce(D.epDir + "Recursos/Broll/" + rows[k][2]), th = c.layers.add(tsrc); th.name = "DYN lista foto " + rows[k][1]; var tsz = 160, tsc = tsz / Math.min(tsrc.width, tsrc.height) * 100, half = tsz / 2 / tsc * 100;
      maskRect(th, tsrc.width / 2 - half, tsrc.height / 2 - half, half * 2, half * 2, 0); pr(th, "pos").setValue([170, ry]);
      K(pr(th, "scl"), [[rt0, [0, 0], 0, 90], [rt0 + 0.16, [tsc * 1.2, tsc * 1.2], 90, 60], [rt0 + 0.26, [tsc, tsc], 60, 0]]); pr(th, "rot").setValue(k % 2 ? 4 : -4);
      th.inPoint = rt0; th.outPoint = ls1; shadowOf(th, 200, 8, 30);
      var pol = shapeRect(c, "DYN lista moldura", tsz + 16, tsz + 16, 170, ry, WH, 3); pol.moveAfter(th); pr(pol, "rot").setValue(k % 2 ? 4 : -4); pol.inPoint = rt0; pol.outPoint = ls1;
      K(pr(pol, "scl"), [[rt0, [0, 0], 0, 90], [rt0 + 0.16, [120, 120], 90, 60], [rt0 + 0.26, [100, 100], 60, 0]]); shadowOf(pol, 200, 8, 30); }
    K(pr(rl2, "pos"), [[rt0, [nx - 70, ry - (rr3.top + rr3.height / 2)], 0, 85], [rt0 + 0.22, [nx, ry - (rr3.top + rr3.height / 2)], 85, 0]]); K(pr(rl2, "op"), [[rt0, 0], [rt0 + 0.12, 100]]);
    rl2.inPoint = rt0; rl2.outPoint = ls1; shadowOf(rl2, 200, 0, 30);
    var xa = drawLine(c, 850, ry - 48, 946, ry + 48, hex("#FF3B30"), 20, rt0 + 0.18, 0.1, ls1), xb = drawLine(c, 946, ry - 48, 850, ry + 48, hex("#FF3B30"), 20, rt0 + 0.28, 0.1, ls1);
    xa.name = "DYN lista X"; xb.name = "DYN lista X"; glowOf(xa, hex("#FF3B30")); glowOf(xb, hex("#FF3B30"));
    var sline = drawLine(c, nx - 10, ry, nx + rr3.width + 10, ry, hex("#FF3B30"), 10, rt0 + 0.34, 0.16, ls1); sline.name = "DYN lista risco"; }
  } catch (er) { log("DYN lista linha " + er.line + ": " + er); }
}
// ---------- etiquetas: "tag" = caixa branca com letra preta; "pill" = palavra colorida dentro de pílula branca desenhada ----------
if (DY.labels) for (var i = 0; i < DY.labels.length; i++) { var Lb = DY.labels[i], lt0 = Lb[0], lt1 = Lb[1], sty = Lb[5] || "tag";
  try {
  var ltx = txt(c, Lb[2], DY.impFont || F.bold, (sty == "tag" ? 92 : 118) * (DY.impFont ? 1.3 : 1), sty == "tag" ? BK : ACC, CJ, 10); ltx.name = "DYN etiqueta " + Lb[2]; var lr = ltx.sourceRectAtTime(lt0 + 0.3, false);
  var lw = lr.width + (sty == "tag" ? 60 : 90), lh = lr.height + (sty == "tag" ? 40 : 56), lv = vecLayer("DYN etiqueta caixa " + Lb[2]), lrc = lv.v.addProperty("ADBE Vector Shape - Rect");
  lrc.property("ADBE Vector Rect Size").setValue([lw, lh]); lrc.property("ADBE Vector Rect Roundness").setValue(sty == "tag" ? 12 : lh / 2);
  if (sty == "tag") { var lfl = lv.v.addProperty("ADBE Vector Graphic - Fill"); lfl.property("ADBE Vector Fill Color").setValue(WH); } else { strokeOf(lv.v, WH, 8); trimIn(lv.v, lt0 + 0.1, 0.4, -100); }
  pr(lv.l, "pos").setValue([Lb[3], Lb[4]]); ltx.parent = lv.l; pr(ltx, "pos").setValue([0, -(lr.top + lr.height / 2)]); ltx.moveBefore(lv.l);
  var lfit = Math.min(100, 980 / lw * 100);
  K(pr(lv.l, "scl"), [[lt0, [0, 0], 0, 90], [lt0 + 0.16, [lfit * 1.15, lfit * 1.15], 90, 60], [lt0 + 0.26, [lfit, lfit], 60, 0], [lt1 - 0.15, [lfit, lfit], 0, 90], [lt1, [0, 0], 90, 0]]);
  pr(lv.l, "rot").setValue(sty == "tag" ? -3 : 0); lv.l.inPoint = lt0; lv.l.outPoint = lt1; ltx.inPoint = lt0; ltx.outPoint = lt1; shadowOf(lv.l, 160, 6, 30); if (sty != "tag") shadowOf(ltx, 200, 0, 30);
  } catch (er) { log("DYN etiqueta linha " + er.line + ": " + er); }
}
// ---------- fundos chapados de cena (ex.: selo sobre fundo escuro) ----------
if (DY.bgs) for (var i = 0; i < DY.bgs.length; i++) { var Bg = DY.bgs[i];
  var bgl = c.layers.addSolid(hex(Bg[2] || "#0B0B0B"), "DYN fundo " + Bg[0], W, H, 1, DUR); bgl.inPoint = Bg[0]; bgl.outPoint = Bg[1];
  try { fx(bgl, "ADBE Ramp", { "ADBE Ramp-0001": [540, 700], "ADBE Ramp-0002": hex(Bg[3] || "#2A2F3A"), "ADBE Ramp-0003": [540, 1900], "ADBE Ramp-0004": hex(Bg[2] || "#0B0B0B"), "ADBE Ramp-0005": 2 }); } catch (er) {}
  if (typeof gw != "undefined" && gw) bgl.moveAfter(gw); }
// ---------- OBJETOS 3D (Advanced 3D + luz de estúdio HDRI) ----------
// "obj3d": [[t0, t1, tipo, x, y, tamanho, {opções}], ...]  tipo: modelo em Recursos/3D (glTF Poly Haven) | "padlock" | "coin" | "card:arquivo.png"
// opções: enter "pop"|"drop"|"slide"(from [x,y]); exit "fly"|"pop"|"fall"(fallAt); ry/rx; swing (graus); spin (graus/s até spinEnd);
//         open (t: arco do cadeado sobe), crack (t: moeda racha), ring [t0,t1] (alarme tremendo), focus (desfoca o falante), bob
var M3 = { magnifying_glass_01: { h: 140, cy: 889 }, security_camera_01: { h: 157, cy: 893 }, fire_alarm: { h: 74, cy: 959 }, circuit_board: { h: 214, cy: 942 } };
var ENV3D = null, MAINC = c, P3 = D.name + " - 3D ";
for (var ii = P.numItems; ii >= 1; ii--) { try { if (P.item(ii) instanceof CompItem && P.item(ii).name.indexOf(P3) == 0) P.item(ii).remove(); } catch (er) {} }
function env3d() { // luzes dentro da comp 3D atual (c)
  var hd = impOnce(D.epDir + "Recursos/3D/hdri/" + (DY.hdri || "studio_small_09_2k.hdr")), hl = c.layers.add(hd); hl.enabled = false; hl.name = "DYN hdri";
  ENV3D = c.layers.addLight("DYN luz de estudio", [540, 960]); try { ENV3D.lightType = LightType.ENVIRONMENT; ENV3D.lightSource = hl; } catch (er) { log("luz 3D: " + er); }
  var kl = c.layers.addLight("DYN luz principal", [540, 960]);
  try { kl.lightType = LightType.POINT; pr(kl, "pos").setValue([1400, -300, -900]); kl.property("ADBE Light Options Group").property("ADBE Light Intensity").setValue(DY.keyLight || 55); } catch (er) { log("luz principal: " + er); } }
function mat(l, metal, refl, gloss) { var mo = l.property("ADBE Material Options Group"); if (!mo) return;
  try { mo.property("ADBE Metal Coefficient").setValue(metal); mo.property("ADBE Reflection Coefficient").setValue(refl); mo.property("ADBE Glossiness Coefficient").setValue(gloss); mo.property("ADBE Specular Coefficient").setValue(70); mo.property("ADBE Shininess Coefficient").setValue(60); } catch (er) { log("material " + er); } }
function extrude(l, depth, bevel) { var eg = l.property("ADBE Extrsn Options Group"); if (!eg) return;
  try { eg.property("ADBE Extrsn Depth").setValue(depth); if (bevel) { eg.property("ADBE Bevel Styles").setValue(4); eg.property("ADBE Bevel Depth").setValue(bevel); } } catch (er) { log("extrusao " + er); } }
function shape3d(name) { var l = c.layers.addShape(); l.name = name; l.threeDLayer = true; var v2 = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"); return { l: l, v: v2 }; }
function fillOf(v2, col) { var f = v2.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(col); return f; }
function T3(l, n) { return tr(l).property({ pos: "ADBE Position", scl: "ADBE Scale", rx: "ADBE Rotate X", ry: "ADBE Rotate Y", rz: "ADBE Rotate Z", anc: "ADBE Anchor Point", op: "ADBE Opacity" }[n]); }
if (DY.obj3d) for (var i = 0; i < DY.obj3d.length; i++) { var Q = DY.obj3d[i], q0 = Q[0], q1 = Q[1], kind = Q[2], qx = Q[3], qy = Q[4], qs = Q[5], QO = Q[6] || {};
  try {
  var pc3 = P.items.addComp(P3 + (i + 1) + " " + kind.replace(/[:\/.]/g, "_"), W, H, 1, DUR, MAINC.frameRate); try { pc3.parentFolder = fComps; } catch (er) {}
  try { pc3.renderer = "ADBE Advanced 3d"; } catch (er) { log("renderer 3D: " + er); } pc3.motionBlur = true; c = pc3;
  env3d(); var root, s3 = 100, extra = [];
  if (kind == "padlock") { // corpo extrudado + arco (traço extrudado) que sobe
    var bd = shape3d("DYN 3D cadeado corpo"), rc3 = bd.v.addProperty("ADBE Vector Shape - Rect"); rc3.property("ADBE Vector Rect Size").setValue([240, 200]); rc3.property("ADBE Vector Rect Roundness").setValue(34);
    fillOf(bd.v, hex(QO.color || "#B9BDC4")); extrude(bd.l, 80, 10); mat(bd.l, 100, 75, 70); root = bd.l;
    var hk = shape3d("DYN 3D cadeado arco"), sp3 = hk.v.addProperty("ADBE Vector Shape - Group"), sh3 = new Shape();
    sh3.vertices = [[-72, 60], [-72, -40], [72, -40], [72, 60]]; sh3.inTangents = [[0, 0], [0, 0], [0, -90], [0, 0]]; sh3.outTangents = [[0, 0], [0, -90], [0, 0], [0, 0]]; sh3.closed = false; sp3.property("ADBE Vector Shape").setValue(sh3);
    var st3 = hk.v.addProperty("ADBE Vector Graphic - Stroke"); st3.property("ADBE Vector Stroke Color").setValue(hex("#D5D8DE")); st3.property("ADBE Vector Stroke Width").setValue(34); try { st3.property("ADBE Vector Stroke Line Cap").setValue(2); } catch (er) {}
    extrude(hk.l, 34, 0); mat(hk.l, 100, 85, 80); hk.l.setParentWithJump(bd.l); T3(hk.l, "pos").setValue([0, -100, 23]); hk.l.moveAfter(bd.l); extra.push(hk.l);
    var kh = shape3d("DYN 3D cadeado fechadura"), ke = kh.v.addProperty("ADBE Vector Shape - Ellipse"); ke.property("ADBE Vector Ellipse Size").setValue([30, 30]);
    var kr = kh.v.addProperty("ADBE Vector Shape - Rect"); kr.property("ADBE Vector Rect Size").setValue([12, 46]); kr.property("ADBE Vector Rect Position").setValue([0, 22]); fillOf(kh.v, hex("#1A1A1A"));
    kh.l.setParentWithJump(bd.l); T3(kh.l, "pos").setValue([0, 10, -2]); extra.push(kh.l);
    s3 = qs / 240 * 100;
    if (QO.open) { var lift = QO.lift || 70, op = QO.open; K(T3(hk.l, "pos"), [[op, [0, -100, 23], 0, 90], [op + 0.12, [0, -100 - lift * 1.15, 23], 90, 60], [op + 0.22, [0, -100 - lift * 0.95, 23], 60, 60], [op + 0.3, [0, -100 - lift, 23], 60, 0]]);
      K(T3(hk.l, "ry"), [[op + 0.1, 0], [op + 0.4, -38]]); }
  } else if (kind == "coin") { // moeda de ouro extrudada com símbolo em relevo
    var cn = shape3d("DYN 3D moeda"), ce3 = cn.v.addProperty("ADBE Vector Shape - Ellipse"); ce3.property("ADBE Vector Ellipse Size").setValue([340, 340]); fillOf(cn.v, hex(QO.color || "#D49A2E")); extrude(cn.l, 30, 7); mat(cn.l, 100, 65, 72); root = cn.l;
    var rg3 = shape3d("DYN 3D moeda aro"), re3 = rg3.v.addProperty("ADBE Vector Shape - Ellipse"); re3.property("ADBE Vector Ellipse Size").setValue([300, 300]);
    var rs3 = rg3.v.addProperty("ADBE Vector Graphic - Stroke"); rs3.property("ADBE Vector Stroke Color").setValue(hex("#F2C25A")); rs3.property("ADBE Vector Stroke Width").setValue(8); extrude(rg3.l, 6, 0); mat(rg3.l, 100, 70, 75);
    rg3.l.setParentWithJump(cn.l); T3(rg3.l, "pos").setValue([0, 0, -4]); extra.push(rg3.l);
    var sy3 = c.layers.addText(QO.symbol || "₿"); sy3.name = "DYN 3D moeda simbolo"; sy3.threeDLayer = true; var sd3 = sy3.property("ADBE Text Properties").property("ADBE Text Document"), tdc = sd3.value;
    tdc.resetCharStyle(); tdc.font = "Arial-BoldMT"; tdc.fontSize = 230; tdc.applyFill = true; tdc.fillColor = hex("#F6CC63"); tdc.justification = CJ; sd3.setValue(tdc);
    var sr3 = sy3.sourceRectAtTime(q0 + 0.5, false); extrude(sy3, 10, 3); mat(sy3, 100, 70, 75);
    sy3.setParentWithJump(cn.l); T3(sy3, "pos").setValue([0, -(sr3.top + sr3.height / 2), -6]); extra.push(sy3);
    s3 = qs / 340 * 100;
  } else if (kind.indexOf("card:") == 0) { // imagem plana girando no espaço (ex.: selo)
    var csrc = impOnce(D.epDir + "Recursos/Broll/" + kind.substr(5)); root = c.layers.add(csrc); root.name = "DYN 3D cartao"; root.threeDLayer = true;
    try { root.property("ADBE Material Options Group").property("ADBE Accepts Lights").setValue(0); } catch (er) {} s3 = qs / csrc.width * 100;
  } else { // modelo glTF
    var mc = M3[kind] || { h: 150, cy: 960 }, msrc = impOnce(D.epDir + "Recursos/3D/" + kind + "/" + kind + ".gltf"); root = c.layers.add(msrc); root.name = "DYN 3D " + kind;
    s3 = qs / mc.h * 100; T3(root, "anc").setValue([0, mc.cy - 960, 0]);
  }
  root.inPoint = q0; root.outPoint = q1; for (var e = 0; e < extra.length; e++) { extra[e].inPoint = q0; extra[e].outPoint = q1; }
  var en3 = QO.enter || "pop", ex3 = QO.exit || "fly", side3 = qx > 540 ? 1 : -1;
  var S = function (k) { return [s3 * k, s3 * k, s3 * k]; };
  var sk3 = []; if (en3 == "pop") sk3.push([q0, S(0), 0, 90], [q0 + 0.16, S(1.15), 90, 60], [q0 + 0.28, S(0.96), 60, 60], [q0 + 0.38, S(1.02), 60, 60], [q0 + 0.48, S(1), 60, 0]); else sk3.push([q0, S(1)]);
  if (ex3 == "pop") sk3.push([q1 - 0.18, S(1.05), 0, 90], [q1, S(0), 90, 0]); else if (ex3 == "fly") sk3.push([q1 - 0.3, S(1)], [q1, S(0.7)]);
  K(T3(root, "scl"), sk3);
  var pk3 = [];
  if (en3 == "drop") pk3.push([q0, [qx, qy - 900, 0], 0, 0], [q0 + 0.32, [qx, qy, 0], 0, 0], [q0 + 0.44, [qx, qy - 50, 0], 0, 80], [q0 + 0.58, [qx, qy, 0], 80, 0]);
  else if (en3 == "slide") pk3.push([q0, [QO.from[0], QO.from[1], 0], 0, 80], [q0 + 0.45, [qx, qy, 0], 80, 0]); else pk3.push([q0, [qx, qy, 0]]);
  if (ex3 == "fly") pk3.push([q1 - 0.3, [qx, qy, 0], 0, 40], [q1, [qx + side3 * 700, qy - 600, -200], 40, 0]);
  else if (ex3 == "fall") pk3.push([QO.fallAt || q1 - 0.5, [qx, qy, 0], 0, 0], [q1, [qx + side3 * 120, qy + 1000, 0], 50, 0]);
  if (pk3.length > 1) K(T3(root, "pos"), pk3); else T3(root, "pos").setValue(pk3[0][1]);
  T3(root, "rx").setValue(QO.rx || 0); T3(root, "ry").setValue(QO.ry || 0);
  var rye = "value";
  if (QO.spin) { var se = QO.spinEnd || q1, dps = QO.spin, turns = Math.max(1, Math.round((se - q0) * dps / 360)); dps = turns * 360 / (se - q0); rye = "value+(time<" + se + "?(time-" + q0 + ")*" + dps + ":" + (turns * 360) + ")"; }
  if (QO.swing) rye += "+" + QO.swing + "*Math.sin((time-" + q0 + ")*1.7)";
  if (ex3 == "fly") rye += "+(time>" + (q1 - 0.3) + "?(time-" + (q1 - 0.3) + ")*" + (side3 * 300) + ":0)";
  T3(root, "ry").expression = rye;
  var bob3 = QO.bob == null ? 12 : QO.bob; T3(root, "pos").expression = "value+[0," + bob3 + "*Math.sin((time-" + q0 + ")*2.2),0]";
  if (QO.ring) T3(root, "rz").expression = "(time>" + QO.ring[0] + "&&time<" + QO.ring[1] + ")?6*Math.sin(time*70):0";
  for (var mbl = 1; mbl <= pc3.numLayers; mbl++) { try { if (!(pc3.layer(mbl) instanceof LightLayer)) pc3.layer(mbl).motionBlur = true; } catch (er) {} }
  c = MAINC; var pl3 = c.layers.add(pc3); pl3.name = "DYN 3D " + kind; pl3.inPoint = q0; pl3.outPoint = q1; pl3.motionBlur = true;
  if (typeof gw != "undefined" && gw) pl3.moveAfter(gw);
  if (QO.open) burst(qx, qy - qs * 0.4, QO.open, hex("#FF3B30"), qs * 1.1);
  if (QO.crack) { var cr3 = QO.crack, cvl = vecLayer("DYN rachadura 3D " + cr3), cp3 = cvl.v.addProperty("ADBE Vector Shape - Group"), cs3 = new Shape(), w3 = qs;
    cs3.vertices = [[qx - 0.03 * w3, qy - 0.46 * w3], [qx + 0.08 * w3, qy - 0.2 * w3], [qx - 0.06 * w3, qy], [qx + 0.1 * w3, qy + 0.2 * w3], [qx - 0.02 * w3, qy + 0.46 * w3]]; cs3.closed = false;
    cp3.property("ADBE Vector Shape").setValue(cs3); strokeOf(cvl.v, hex("#1A0800"), w3 * 0.035); trimIn(cvl.v, cr3, 0.1);
    cvl.l.inPoint = cr3; cvl.l.outPoint = (ex3 == "fall" ? (QO.fallAt || q1 - 0.5) : q1 - 0.3); burst(qx, qy, cr3, hex("#FF3B30"), qs);
    var rgw = fx(cvl.l, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 230, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 22 }); try { rgw.property("ADBE Drop Shadow-0001").setValue(hex("#FF3B30")); } catch (er) {} }
  if (QO.focus) { var fo = c.layers.addSolid(BK, "DYN foco " + q0, W, H, 1, DUR); fo.adjustmentLayer = true; fo.moveBefore(v); fo.inPoint = q0; fo.outPoint = q1;
    var gbf = fx(fo, "ADBE Gaussian Blur 2", { "ADBE Gaussian Blur 2-0003": 1 }); K(gbf.property("ADBE Gaussian Blur 2-0001"), [[q0, 0], [q0 + 0.3, QO.focus], [q1 - 0.3, QO.focus], [q1, 0]]); }
  } catch (er) { c = MAINC; log("DYN 3D " + kind + " linha " + er.line + ": " + er); }
}
// ---------- CANCELADO piscando (ou outro texto de alerta) ----------
if (DY.blinks) for (var i = 0; i < DY.blinks.length; i++) { var Bk = DY.blinks[i];
  var btx = txt(c, Bk[2], F.head, Bk[5] || 90, hex(Bk[6] || "#FF3B30"), CJ, 30); btx.name = "DYN pisca " + Bk[2]; var brr = btx.sourceRectAtTime(Bk[0] + 0.2, false);
  var bbx = shapeRect(c, "DYN pisca caixa", brr.width + 40, brr.height + 26, Bk[3], Bk[4], hex("#0B0B0B"), 6); btx.parent = bbx; pr(btx, "pos").setValue([0, -(brr.top + brr.height / 2)]); btx.moveBefore(bbx);
  pr(bbx, "op").expression = "Math.floor((time-" + Bk[0] + ")*7)%2?100:30"; pr(btx, "op").expression = "Math.floor((time-" + Bk[0] + ")*7)%2?100:30";
  bbx.inPoint = Bk[0]; btx.inPoint = Bk[0]; bbx.outPoint = Bk[1]; btx.outPoint = Bk[1];
  var bgl2 = fx(btx, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 20 }); try { bgl2.property("ADBE Drop Shadow-0001").setValue(hex(Bk[6] || "#FF3B30")); } catch (er) {} }
// ---------- tranco (tremor curto da tela inteira nos impactos) ----------
if (DY.jolts) for (var i = 0; i < DY.jolts.length; i++) { var jt = DY.jolts[i];
  var jl = c.layers.addSolid(BK, "DYN tranco " + jt, W, H, 1, DUR); jl.adjustmentLayer = true; jl.inPoint = jt; jl.outPoint = jt + 0.14;
  var jtf = fx(jl, "ADBE Geometry2"); jtf.property("ADBE Geometry2-0002").expression = "wiggle(40,22)"; jtf.property("ADBE Geometry2-0003").setValue(104); }

// ---------- transições ----------
if (DY.trans) for (var i = 0; i < DY.trans.length; i++) { var X = DY.trans[i], xt = X[0], kd = X[1], xc = X[2] ? hex(X[2]) : (kd == "circle" ? WH : BK);
  try {
  if (kd == "ink") { // mancha de tinta: máscara que cresce com borda rasgada, cobre tudo em 0,45 s
    var ik = c.layers.addSolid(xc, "DYN tinta " + xt, W, H, 1, DUR), m = ik.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"), es = new Shape(), cx = X[3] || 180, cy = X[4] || 1650, rr2 = 60;
    es.vertices = [[cx, cy - rr2], [cx + rr2, cy], [cx, cy + rr2], [cx - rr2, cy]]; es.inTangents = [[-33, 0], [0, -33], [33, 0], [0, 33]]; es.outTangents = [[33, 0], [0, 33], [-33, 0], [0, -33]]; es.closed = true;
    m.property("ADBE Mask Shape").setValue(es); K(m.property("ADBE Mask Offset"), [[xt - 0.32, 0, 60, 10], [xt, 2300, 90, 33]]);
    var m2 = ik.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"), es2 = new Shape(), hx2 = 1080 - cx, hy2 = 1920 - cy; m2.maskMode = MaskMode.SUBTRACT;
    es2.vertices = [[hx2, hy2 - rr2], [hx2 + rr2, hy2], [hx2, hy2 + rr2], [hx2 - rr2, hy2]]; es2.inTangents = es.inTangents; es2.outTangents = es.outTangents; es2.closed = true;
    m2.property("ADBE Mask Shape").setValue(es2); K(m2.property("ADBE Mask Offset"), [[xt + 0.02, -80, 0, 0], [xt + 0.05, 0, 60, 10], [xt + 0.42, 2300, 90, 33]]);
    fx(ik, "ADBE Roughen Edges", { "ADBE Roughen Edges-0002": 160, "ADBE Roughen Edges-0005": 260 });
    try { fx(ik, "ADBE Turbulent Displace", { "ADBE Turbulent Displace-0002": 60, "ADBE Turbulent Displace-0003": 90 }); } catch (er) {}
    ik.inPoint = xt - 0.32; ik.outPoint = xt + 0.44; }
  else if (kd == "circle") { // círculo que cresce do canto e some sobre a cena nova
    var cv = vecLayer("DYN circulo " + xt), ce = cv.v.addProperty("ADBE Vector Shape - Ellipse"); ce.property("ADBE Vector Ellipse Size").setValue([100, 100]);
    var cf = cv.v.addProperty("ADBE Vector Graphic - Fill"); cf.property("ADBE Vector Fill Color").setValue(xc); pr(cv.l, "pos").setValue([X[3] || 160, X[4] || 1760]);
    K(pr(cv.l, "scl"), [[xt, [0, 0], 0, 10], [xt + 0.38, [5200, 5200], 92, 33]]); K(pr(cv.l, "op"), [[xt + 0.38, 100], [xt + 0.5, 0]]); cv.l.inPoint = xt; cv.l.outPoint = xt + 0.52; }
  else if (kd == "glitch") { // falha digital: imagem pula em degraus + faixas ciano/magenta piscando, 0,4 s centrado em xt
    var gd = X[3] || 0.4, g0 = xt - gd / 2, fr = 1 / 15, ga = c.layers.addSolid(BK, "DYN glitch " + xt, W, H, 1, DUR); ga.adjustmentLayer = true; ga.inPoint = g0; ga.outPoint = xt + gd / 2;
    try { var ww = fx(ga, "ADBE Wave Warp"); ww.property("ADBE Wave Warp-0001").setValue(2); ww.property("ADBE Wave Warp-0002").setValue(26); ww.property("ADBE Wave Warp-0003").setValue(140); ww.property("ADBE Wave Warp-0004").setValue(0); ww.property("ADBE Wave Warp-0005").setValue(6); } catch (er) { log("wave " + er); }
    var gblk = c.layers.addSolid(BK, "DYN glitch preto", W, H, 1, DUR); gblk.inPoint = xt - 1 / 30; gblk.outPoint = xt;
    var gtf = fx(ga, "ADBE Geometry2"), gP = gtf.property("ADBE Geometry2-0002"), gS = gtf.property("ADBE Geometry2-0003"), seed = 7;
    var rnd = function () { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
    var gn = Math.max(2, Math.round(gd / fr)); for (var gk = 0; gk <= gn; gk++) { var gtk = g0 + gk * fr, last = gk == gn; gP.setValueAtTime(gtk, last ? [540, 960] : [540 + (rnd() - 0.5) * 160, 960 + (rnd() - 0.5) * 40]); gS.setValueAtTime(gtk, last ? 100 : 100 + rnd() * 14); }
    for (var gj = 1; gj <= gP.numKeys; gj++) { try { gP.setInterpolationTypeAtKey(gj, KeyframeInterpolationType.HOLD); gS.setInterpolationTypeAtKey(gj, KeyframeInterpolationType.HOLD); } catch (er) {} }
    try { fx(ga, "ADBE Tint", { "ADBE Tint-0003": 40 }); } catch (er) {}
    var gcols = DY.glitchCols || ["#FF7A1A", "#FFFFFF", "#FF3B30", "#FF7A1A", "#FFFFFF", "#FF3B30"];
    for (var gb = 0; gb < Math.min(6, gn); gb++) { var bh2 = 20 + Math.round(rnd() * 90), by = Math.round(rnd() * 1700) + 100, bt = g0 + gb * fr;
      var band = c.layers.addSolid(hex(gcols[gb]), "DYN glitch faixa", W, bh2, 1, DUR); band.blendingMode = BlendingMode.ADD; pr(band, "pos").setValue([540 + (rnd() - 0.5) * 200, by]); pr(band, "op").setValue(70);
      band.inPoint = bt; band.outPoint = bt + fr * 2; } }
  else if (kd == "whip") { var wl = c.layers.addSolid(BK, "DYN chicote " + xt, W, H, 1, DUR); wl.adjustmentLayer = true; wl.inPoint = xt - 0.14; wl.outPoint = xt + 0.14;
    var db = fx(wl, "ADBE Motion Blur"); try { db.property("ADBE Motion Blur-0001").setValue(90); K(db.property("ADBE Motion Blur-0002"), [[xt - 0.14, 0], [xt, 160], [xt + 0.14, 0]]); } catch (er) { log("whip " + er); }
    var wt = fx(wl, "ADBE Geometry2"); K(wt.property("ADBE Geometry2-0002"), [[xt - 0.14, [540, 960]], [xt - 0.001, [540 - 260 * (X[3] || 1), 960]], [xt, [540 + 260 * (X[3] || 1), 960]], [xt + 0.14, [540, 960]]]); }
  else { // luz estourando que atravessa a tela
    var lg = c.layers.addSolid(X[2] ? xc : hex("#FFD7A0"), "DYN luz " + xt, W, H, 1, DUR); lg.blendingMode = BlendingMode.ADD; maskRect(lg, 240, -200, 600, 2320, 380);
    K(pr(lg, "pos"), [[xt, [-500, 960], 33, 33], [xt + 0.55, [1600, 960], 33, 33]]); K(pr(lg, "op"), [[xt, 0], [xt + 0.22, 100], [xt + 0.55, 0]]); lg.inPoint = xt; lg.outPoint = xt + 0.56; }
  } catch (er) { log("DYN transicao " + kd + " " + xt + " linha " + er.line + ": " + er); }
}
try { c.motionBlur = true; c.shutterAngle = 180; for (var mb = 1; mb <= c.numLayers; mb++) { var lmb = c.layer(mb); try { if (!(lmb instanceof LightLayer) && !(lmb instanceof CameraLayer)) lmb.motionBlur = true; } catch (er) {} } } catch (er) {}
} catch (err) { log("ERRO dinamico linha " + err.line + ": " + err.toString()); }
