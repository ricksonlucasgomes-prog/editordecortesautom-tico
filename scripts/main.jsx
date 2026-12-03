// ===== Modelo de motion — cortes do Podcast Assego (vertical 1080x1920) =====
// Base: clipe rastreado (já sem pausas). Camadas: vídeo, degradê, manchete do gancho, selos de nome, frases de destaque, legendas, tela final, flash.
try {
var P = app.project;
if (P && P.numItems > 0 && P.dirty) { var bkf = new File(D.epDir + "Backups/" + (P.file ? P.file.name.replace(".aep", "") : "sem_titulo") + " (backup " + new Date().getTime() + ").aep"); new Folder(D.epDir + "Backups").create(); P.save(bkf); log("backup: " + bkf.fsName); }
var EPF = new File(D.epAep);
if (!(P && P.file && P.file.fsName == EPF.fsName)) { if (P) P.close(CloseOptions.DO_NOT_SAVE_CHANGES); if (EPF.exists) app.open(EPF); else app.newProject(); P = app.project; }
P.bitsPerChannel = 8;
function findItem(n) { for (var i = 1; i <= P.numItems; i++) if (P.item(i).name == n) return P.item(i); return null; }
var CNAME = D.name; var old = findItem(CNAME); if (old) old.remove();
var W = 1080, H = 1920, FPS = 30, DUR = D.dur;
var C = { ink: hex("#0A1424"), navy: hex("#13284A"), cream: hex("#F5F2EA"), gold: hex("#E8B23A"), red: hex("#D83A3A"), blue: hex("#3DA5FF") }; for (var pk in D.palette) C[pk] = hex(D.palette[pk]);
var F = { head: "BebasNeue-Regular", bold: "Bahnschrift-BoldCondensed", semi: "Bahnschrift-SemiBoldCondensed" }; for (var fk in D.fonts) F[fk] = D.fonts[fk];
var LJ = ParagraphJustification.LEFT_JUSTIFY, CJ = ParagraphJustification.CENTER_JUSTIFY;
var fMedia = findItem("01_MEDIA") || P.items.addFolder("01_MEDIA"), fAudio = findItem("02_AUDIO") || P.items.addFolder("02_AUDIO"), fComps = findItem("03_COMPS") || P.items.addFolder("03_COMPS");
function imp(path, folder) { var it = P.importFile(new ImportOptions(new File(path))); it.parentFolder = folder; return it; }
var vid = imp(D.video, fMedia), sfx = imp(D.sfx, fAudio);
var c = P.items.addComp(CNAME, W, H, 1, DUR, FPS); c.parentFolder = fComps; c.motionBlur = true; c.shutterAngle = 180;
var bg = c.layers.addSolid(C.ink, "FUNDO", W, H, 1, DUR);

// ---------- vídeo (rastreado) com punch leve nas ênfases ----------
var v = c.layers.add(vid); v.name = "VIDEO rastreado"; v.startTime = 0;
pr(v, "scl").expression = 'var H=' + D.hitsStr + ';var s=100;for(var i=0;i<H.length;i++){var d=time-H[i][0];if(d>=0)s=Math.max(s,100+H[i][1]*Math.exp(-d*1.2));}[s,s]';
pr(v, "pos").expression = 'var H=' + D.hitsStr + ';var o=[0,0];for(var i=0;i<H.length;i++){var d=time-H[i][0];if(d>=0&&d<0.6){var a=H[i][1]*1.4*Math.exp(-d*9);o=add(o,[a*Math.sin(d*55),a*0.6*Math.cos(d*47)]);}}add(value,o);';
fx(v, "ADBE Brightness & Contrast 2", { "ADBE Brightness & Contrast 2-0001": D.bright || 0, "ADBE Brightness & Contrast 2-0002": D.contrast || 14 });
if (D.sharpen) try { var shp = v.property("ADBE Effect Parade").addProperty("ADBE Sharpen"); shp.property(1).setValue(D.sharpen); } catch (er) { log("sharpen " + er); }
try { fx(v, "ADBE Vibrance", { "ADBE Vibrance-0001": 18 }); } catch (e) {}
fx(v, "CC Vignette", { "CS Vignette-0001": 30 });
v.outPoint = D.speechEnd + 0.05;
// ---------- letras atrás da pessoa (recorte por máscara) ----------
if (D.behind) for (var i = 0; i < D.behind.length; i++) { var Bh = D.behind[i], b0 = Bh[0], b1 = Bh[1];
  var bcol = Bh[3] == "red" ? C.red : (Bh[3] == "blue" ? C.blue : (Bh[3] == "gold" ? C.gold : C.cream));
  var pc = v.duplicate(); pc.name = "PESSOA recorte " + Bh[2]; pc.inPoint = b0; pc.outPoint = b1;
  if (Bh[2].indexOf("img:") == 0) { // FOTO atrás da pessoa: card com moldura que entra girando por trás da cabeça
    var bimg = imp(D.epDir + "Recursos/Broll/" + Bh[2].substr(4), fMedia), bw = Bh[3] || 900, bs = bw / bimg.width * 100, by = Bh[4] || 520;
    var fr = shapeRect(c, "ATRAS moldura", bw + 24, bimg.height * bs / 100 + 24, 540, by, C.cream, 10); fr.inPoint = b0; fr.outPoint = b1; fr.moveAfter(pc);
    fx(fr, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 180, "ADBE Drop Shadow-0004": 16, "ADBE Drop Shadow-0005": 50 });
    var bi = c.layers.add(bimg); bi.name = "ATRAS foto"; bi.inPoint = b0; bi.outPoint = b1; bi.moveBefore(fr); bi.motionBlur = true; pr(bi, "pos").setValue([540, by]);
    if (Bh[5] == "nocard") { fr.enabled = false; fx(bi, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 50 }); }
    var seq = [[b0, [bs * 0.4, bs * 0.4], 0, 90], [b0 + 0.25, [bs * 1.05, bs * 1.05], 90, 60], [b0 + 0.36, [bs, bs], 60, 0], [b1, [bs * 1.07, bs * 1.07]]];
    K(pr(bi, "scl"), seq); K(pr(fr, "scl"), [[b0, [40, 40], 0, 90], [b0 + 0.25, [105, 105], 90, 60], [b0 + 0.36, [100, 100], 60, 0], [b1, [107, 107]]]);
    K(pr(bi, "rot"), [[b0, -14, 0, 90], [b0 + 0.36, -3, 90, 0]]); K(pr(fr, "rot"), [[b0, -14, 0, 90], [b0 + 0.36, -3, 90, 0]]);
    K(pr(bi, "op"), [[b0, 0], [b0 + 0.04, 100], [b1 - 0.08, 100], [b1, 0]]); K(pr(fr, "op"), [[b0, 0], [b0 + 0.04, 100], [b1 - 0.08, 100], [b1, 0]]);
    var mk = c.layers.add(imp(D.epDir + (D.maskDir || "Recursos/Mascaras/") + "mask_" + (b0 < 10 ? "0" : "") + b0.toFixed(2) + ".mp4", fMedia)); mk.name = "MASCARA foto";
    mk.startTime = b0; mk.inPoint = b0; mk.outPoint = b1; try { mk.audioEnabled = false; } catch (er) {} mk.moveBefore(pc);
    pr(mk, "scl").expression = pr(v, "scl").expression; pr(mk, "pos").expression = pr(v, "pos").expression;
    try { pc.setTrackMatte(mk, TrackMatteType.LUMA); } catch (er) { pc.trackMatteType = TrackMatteType.LUMA; }
    continue;
  }
  var bt = txt(c, Bh[2], F.head, Bh[4] || 400, bcol, CJ, Bh[6] || 0); bt.name = "ATRAS " + Bh[2]; bt.moveAfter(pc);
  var br = bt.sourceRectAtTime(b0 + 0.3, false); var fitS = Math.min(100, 94000 / br.width);
  pr(bt, "pos").setValue([540, (Bh[5] || 440) - (br.top + br.height / 2) * fitS / 100]); bt.inPoint = b0; bt.outPoint = b1; bt.motionBlur = true;
  K(pr(bt, "scl"), [[b0, [fitS * 0.55, fitS * 0.55], 33, 90], [b0 + 0.22, [fitS, fitS], 90, 33], [b1, [fitS * 1.06, fitS * 1.06]]]);
  K(pr(bt, "op"), [[b0, 0], [b0 + 0.06, 100], [b1 - 0.1, 100], [b1, 0]]);
  var mk = c.layers.add(imp(D.epDir + (D.maskDir || "Recursos/Mascaras/") + "mask_" + (b0 < 10 ? "0" : "") + b0.toFixed(2) + ".mp4", fMedia)); mk.name = "MASCARA " + Bh[2];
  mk.startTime = b0; mk.inPoint = b0; mk.outPoint = b1; try { mk.audioEnabled = false; } catch (er) {} mk.moveBefore(pc);
  pr(mk, "scl").expression = pr(v, "scl").expression; pr(mk, "pos").expression = pr(v, "pos").expression;
  try { pc.setTrackMatte(mk, TrackMatteType.LUMA); } catch (er) { pc.trackMatteType = TrackMatteType.LUMA; }
}
// ---------- GRIDS (estilo Daniel Penin): "topic" = tela de tópico em grid; "card" = pessoa em card 80% sobre grid ----------
function gridBG(name, t0, t1) {
  var gb = c.layers.addSolid(C.ink, name + " fundo", W, H, 1, DUR); gb.inPoint = t0; gb.outPoint = t1;
  fx(gb, "ADBE Ramp", { "ADBE Ramp-0001": [540, 900], "ADBE Ramp-0002": C.navy, "ADBE Ramp-0003": [540, 1900], "ADBE Ramp-0004": C.ink, "ADBE Ramp-0005": 2 });
  var gs = c.layers.addShape(); gs.name = name + " linhas"; gs.inPoint = t0; gs.outPoint = t1;
  var cont = gs.property("ADBE Root Vectors Group");
  var dirs = [[2, 4000, 72, 0], [4000, 2, 0, 72]];
  for (var d = 0; d < 2; d++) { var g = cont.addProperty("ADBE Vector Group"); var gv = g.property("ADBE Vectors Group");
    var rc = gv.addProperty("ADBE Vector Shape - Rect"); rc.property("ADBE Vector Rect Size").setValue([dirs[d][0], dirs[d][1]]);
    addFill(gv, C.cream);
    var rp = gv.addProperty("ADBE Vector Filter - Repeater"); rp.property("ADBE Vector Repeater Copies").setValue(56);
    rp.property("ADBE Vector Repeater Transform").property("ADBE Vector Repeater Position").setValue([dirs[d][2], dirs[d][3]]);
    g.property("ADBE Vector Transform Group").property("ADBE Vector Position").expression = d == 0 ? "[-2000 + (time*40)%72, 0]" : "[0, -2000 + (time*40)%72]"; }
  pr(gs, "pos").setValue([540, 960]); pr(gs, "op").setValue(42);
  try { var oc = gs.property("ADBE Effect Parade").addProperty("ADBE Optics Compensation"); oc.property(1).setValue(72); oc.property(2).setValue(1); } catch (er) { log("optics " + er); }
  var gw = c.layers.addSolid(C.blue, name + " brilho", W, H, 1, DUR); gw.inPoint = t0; gw.outPoint = t1; gw.blendingMode = BlendingMode.SCREEN;
  fx(gw, "ADBE Ramp", { "ADBE Ramp-0001": [540, 960], "ADBE Ramp-0002": C.blue, "ADBE Ramp-0003": [540, 1700], "ADBE Ramp-0004": [0, 0, 0], "ADBE Ramp-0005": 2 }); pr(gw, "op").setValue(38);
  K(pr(gb, "op"), [[t0, 0], [t0 + 0.08, 100], [t1 - 0.06, 100], [t1, 0]]); K(pr(gs, "scl"), [[t0, [118, 118], 0, 80], [t0 + 0.4, [100, 100], 80, 0]]);
  return [gb, gs, gw];
}
if (D.grids) for (var i = 0; i < D.grids.length; i++) { var G = D.grids[i], g0 = G[1], g1 = G[2];
  var bgL = gridBG("GRID " + G[0] + " " + g0, g0, g1);
  if (G[0] == "card") {
    var cd = v.duplicate(); cd.name = "GRID card video"; cd.inPoint = g0; cd.outPoint = g1; for (var q = cd.property("ADBE Effect Parade").numProperties; q >= 1; q--) {}
    pr(cd, "scl").expression = ""; pr(cd, "pos").expression = "";
    var cw = 820, ch = 1280; var mk2 = cd.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"); var sh = new Shape();
    sh.vertices = [[540 - cw / 2, 960 - ch / 2], [540 + cw / 2, 960 - ch / 2], [540 + cw / 2, 960 + ch / 2], [540 - cw / 2, 960 + ch / 2]]; sh.closed = true; mk2.property("ADBE Mask Shape").setValue(sh);
    var brd = shapeRect(c, "GRID card borda", cw * 0.82 + 20, ch * 0.82 + 20, 540, 960, C.cream, 30);
    var mkv = new Shape(); mkv.vertices = sh.vertices; mkv.closed = true; try { mk2.property("ADBE Mask Feather").setValue([0, 0]); } catch (er) {} brd.inPoint = g0; brd.outPoint = g1; brd.moveBefore(bgL[2]);
    fx(brd, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 20, "ADBE Drop Shadow-0005": 70 });
    cd.moveBefore(brd);
    var cs = [[g0, [70, 70], 0, 90], [g0 + 0.3, [102, 102], 90, 60], [g0 + 0.42, [100, 100], 60, 0], [g1, [103, 103]]];
    K(pr(cd, "scl"), [[g0, [70 * 0.82, 70 * 0.82], 0, 90], [g0 + 0.3, [102 * 0.82, 102 * 0.82], 90, 60], [g0 + 0.42, [100 * 0.82, 100 * 0.82], 60, 0], [g1, [103 * 0.82, 103 * 0.82]]]);
    K(pr(brd, "scl"), cs); K(pr(cd, "rot"), [[g0, -6, 0, 90], [g0 + 0.42, 0, 90, 0]]); K(pr(brd, "rot"), [[g0, -6, 0, 90], [g0 + 0.42, 0, 90, 0]]);
    cd.motionBlur = true; brd.motionBlur = true;
  } else {
    var tA = txt(c, G[3], F.head, 300, C.cream, CJ, 0); tA.name = "GRID topo " + G[3]; tA.inPoint = g0; tA.outPoint = g1; tA.motionBlur = true;
    var rA = tA.sourceRectAtTime(g0 + 0.3, false), sA = Math.min(100, 900 / rA.width * 100);
    pr(tA, "pos").setValue([540, 900 - (rA.top + rA.height / 2) * sA / 100]);
    K(pr(tA, "scl"), [[g0 + 0.05, [0, 0], 0, 90], [g0 + 0.3, [sA * 1.12, sA * 1.12], 90, 60], [g0 + 0.42, [sA, sA], 60, 0], [g1, [sA * 1.05, sA * 1.05]]]);
    K(pr(tA, "rot"), [[g0 + 0.05, 10, 0, 90], [g0 + 0.42, 0, 90, 0], [g1, -2]]);
    fx(tA, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 10, "ADBE Drop Shadow-0005": 30 });
    var tB = txt(c, G[4], F.head, 150, C.gold, CJ, 0); tB.name = "GRID sub " + G[4]; tB.inPoint = g0; tB.outPoint = g1; tB.motionBlur = true;
    var rB = tB.sourceRectAtTime(g0 + 0.3, false), sB = Math.min(100, 940 / rB.width * 100);
    var yB = 900 + (rA.height * sA / 100) / 2 + 50 + (rB.height * sB / 100) / 2;
    K(pr(tB, "pos"), [[g0 + 0.2, [1700, yB - (rB.top + rB.height / 2) * sB / 100], 0, 100], [g0 + 0.5, [540, yB - (rB.top + rB.height / 2) * sB / 100], 100, 0]]); pr(tB, "scl").setValue([sB, sB]);
    fx(tB, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 210, "ADBE Drop Shadow-0004": 6, "ADBE Drop Shadow-0005": 14 }); var gg = fx(tB, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 140, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 30 }); try { gg.property("ADBE Drop Shadow-0001").setValue(C.gold); } catch (er) {}
    if (G[5] == "bars") { // ícone: 3 barras subindo (ranking), a maior dourada
      var bh = [150, 230, 340], bc = [C.cream, C.cream, C.gold];
      for (var b = 0; b < 3; b++) { var bar2 = shapeRect(c, "GRID barra " + b, 96, bh[b], 420 + b * 120, 0, bc[b], 10); bar2.inPoint = g0; bar2.outPoint = g1;
        pr(bar2, "anc").setValue([0, bh[b] / 2]); pr(bar2, "pos").setValue([420 + b * 120, 640]);
        K(pr(bar2, "scl"), [[g0 + 0.25 + b * 0.1, [100, 0], 0, 90], [g0 + 0.55 + b * 0.1, [100, 112], 90, 60], [g0 + 0.68 + b * 0.1, [100, 100], 60, 0]]); bar2.motionBlur = true; }
    }
  }
}
// ---------- CENÁRIO GRID: pessoa recortada na frente do grid, fotos em cards flutuando atrás dela ----------
if (D.scenes) for (var i = 0; i < D.scenes.length; i++) { var Sc = D.scenes[i], c0 = Sc[0], c1 = Sc[1], fs = Sc[2];
  var gls = gridBG("CENA " + c0, c0, c1), topL = gls[2];
  var pos = [[300, 560, -7], [790, 820, 6], [320, 1060, -4]];
  for (var k = 0; k < fs.length; k++) { var im = imp(D.epDir + "Recursos/Broll/" + fs[k], fMedia), cw2 = 560, cs2 = cw2 / im.width * 100, chh2 = im.height * cs2 / 100;
    var tk = c0 + 0.15 + k * 1.1, P0 = pos[k % 3];
    var fr2 = c.layers.addSolid(C.cream, "CENA card " + k, Math.round(cw2 + 18), Math.round(chh2 + 18), 1, DUR); fr2.inPoint = tk; fr2.outPoint = c1; fr2.motionBlur = true; fr2.moveBefore(topL);
    var ph2 = c.layers.add(im); ph2.name = "CENA foto " + k; ph2.inPoint = tk; ph2.outPoint = c1; ph2.motionBlur = true; ph2.moveBefore(fr2); ph2.parent = fr2;
    pr(ph2, "pos").setValue([(cw2 + 18) / 2, (chh2 + 18) / 2]); pr(ph2, "scl").setValue([cs2, cs2]);
    fx(fr2, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 190, "ADBE Drop Shadow-0004": 18, "ADBE Drop Shadow-0005": 55 });
    var fromX = P0[0] < 540 ? -500 : 1600;
    K(pr(fr2, "pos"), [[tk, [fromX, P0[1] + 200], 0, 90], [tk + 0.4, [P0[0], P0[1]], 90, 0]]);
    pr(fr2, "pos").expression = "value + [0, 14*Math.sin((time+" + k + ")*1.6)]";
    K(pr(fr2, "rot"), [[tk, P0[2] * 4, 0, 90], [tk + 0.4, P0[2], 90, 0]]); K(pr(fr2, "scl"), [[tk, [60, 60], 0, 90], [tk + 0.3, [104, 104], 90, 60], [tk + 0.42, [100, 100], 60, 0], [c1, [106, 106]]]);
    topL = ph2; }
  var pcS = v.duplicate(); pcS.name = "CENA pessoa"; pcS.inPoint = c0; pcS.outPoint = c1; pcS.moveBefore(topL);
  var mkS = c.layers.add(imp(D.epDir + (D.maskDir || "Recursos/Mascaras/") + "mask_" + (c0 < 10 ? "0" : "") + c0.toFixed(2) + ".mp4", fMedia)); mkS.name = "CENA mascara";
  mkS.startTime = c0; mkS.inPoint = c0; mkS.outPoint = c1; try { mkS.audioEnabled = false; } catch (er) {} mkS.moveBefore(pcS);
  // paralaxe: a pessoa cresce devagar (mais perto da câmera) enquanto o grid já desacelerou
  var par = 'var d=Math.max(0,time-' + c0 + ');var m=1+0.05*Math.min(1,d/' + (c1 - c0) + ');';
  pr(pcS, "scl").expression = par + '[100*m,100*m]'; pr(mkS, "scl").expression = par + '[100*m,100*m]';
  pr(pcS, "pos").expression = ""; pr(mkS, "pos").expression = "";
  try { pcS.setTrackMatte(mkS, TrackMatteType.LUMA); } catch (er) { pcS.trackMatteType = TrackMatteType.LUMA; }
  fx(pcS, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 160, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 40 });
}
// ---------- FLUXO explicativo: título + caixas que aparecem na hora da fala, setas e uma moeda descendo pelas etapas ----------
if (D.flows) for (var i = 0; i < D.flows.length; i++) { var Fl = D.flows[i], f0 = Fl[0], f1 = Fl[1], st = Fl[3];
  gridBG("FLUXO " + f0, f0, f1);
  var ft = txt(c, Fl[2], F.head, 190, C.gold, CJ, 20); ft.name = "FLUXO titulo " + Fl[2]; ft.inPoint = f0; ft.outPoint = f1; ft.motionBlur = true;
  var fr0 = ft.sourceRectAtTime(f0 + 0.3, false), fs0 = Math.min(100, 940 / fr0.width * 100); pr(ft, "pos").setValue([540, 330 - (fr0.top + fr0.height / 2) * fs0 / 100]);
  K(pr(ft, "scl"), [[f0, [0, 0], 0, 90], [f0 + 0.22, [fs0 * 1.12, fs0 * 1.12], 90, 60], [f0 + 0.32, [fs0, fs0], 60, 0]]);
  var fg = fx(ft, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 140, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 34 }); try { fg.property("ADBE Drop Shadow-0001").setValue(C.gold); } catch (er) {}
  var ys = [], n = st.length; for (var k = 0; k < n; k++) ys.push(600 + k * 270);
  for (var k = 0; k < n; k++) { var S2 = st[k], sk = S2[0], scol = S2[2] == "red" ? C.red : (S2[2] == "gold" ? C.gold : C.cream);
    var bx = shapeRect(c, "FLUXO caixa " + k, 760, 170, 520, ys[k], scol, 30); bx.inPoint = sk - 0.05; bx.outPoint = f1;
    fx(bx, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 180, "ADBE Drop Shadow-0004": 14, "ADBE Drop Shadow-0005": 40 });
    var bt2 = txt(c, S2[1], F.head, 112, S2[2] == "red" ? C.cream : C.ink, CJ, 4); bt2.name = "FLUXO texto " + k; bt2.inPoint = sk - 0.05; bt2.outPoint = f1;
    var br2 = bt2.sourceRectAtTime(sk + 0.2, false), bs2 = Math.min(100, 700 / br2.width * 100); pr(bt2, "pos").setValue([520, ys[k] - (br2.top + br2.height / 2) * bs2 / 100]);
    var popK = [[sk - 0.05, [0, 0], 0, 90], [sk + 0.15, [108, 108], 90, 60], [sk + 0.26, [100, 100], 60, 0]];
    K(pr(bx, "scl"), popK); K(pr(bt2, "scl"), [[sk - 0.05, [0, 0], 0, 90], [sk + 0.15, [bs2 * 1.08, bs2 * 1.08], 90, 60], [sk + 0.26, [bs2, bs2], 60, 0]]);
    bx.motionBlur = true; bt2.motionBlur = true;
    if (k > 0) { var ar = shapeRect(c, "FLUXO seta " + k, 14, 70, 520, ys[k] - 135, C.cream, 6); ar.inPoint = sk - 0.15; ar.outPoint = f1;
      pr(ar, "anc").setValue([0, -35]); pr(ar, "pos").setValue([520, ys[k] - 170]); K(pr(ar, "scl"), [[sk - 0.15, [100, 0]], [sk, [100, 100]]]); } }
  // moeda R$ descendo de caixa em caixa
  var cn = shapeRect(c, "FLUXO moeda", 110, 110, 0, 0, C.gold, 55); cn.inPoint = st[0][0]; cn.outPoint = f1; cn.motionBlur = true;
  var ctx = txt(c, Fl[4] || "R$", F.head, 64, C.ink, CJ, 0); ctx.name = "FLUXO moeda txt"; ctx.inPoint = st[0][0]; ctx.outPoint = f1; ctx.parent = cn;
  var cr = ctx.sourceRectAtTime(st[0][0] + 0.2, false); pr(ctx, "pos").setValue([0, -(cr.top + cr.height / 2)]);
  var ck = []; for (var k = 0; k < n; k++) ck.push([st[k][0] + 0.1, [975, ys[k]], 0, 80]);
  K(pr(cn, "pos"), ck); K(pr(cn, "rot"), [[st[0][0], 0], [f1, Fl[4] ? 0 : 360 * n]]);
}
var gd = c.layers.addSolid(C.ink, "DEGRADE inferior", W, H, 1, DUR); maskRect(gd, -300, 1120, 1680, 1200, 520); pr(gd, "op").setValue(88);
var gt = c.layers.addSolid(C.ink, "DEGRADE superior", W, H, 1, DUR); maskRect(gt, -300, -700, 1680, 1050, 380); pr(gt, "op").setValue(0);
if (D.hookStyle != "neon" && D.hookStyle != "none") K(pr(gt, "op"), [[0, 80], [D.hookEnd, 80], [D.hookEnd + 0.4, 0]]);

// ---------- zoom-cuts (estilo principal): camada de ajuste com Transform logo acima do vídeo ----------
if (D.zooms) for (var i = 0; i < D.zooms.length; i++) { var Z = D.zooms[i];
  var za = c.layers.addSolid(C.ink, "ZOOM CUT " + Z[0], W, H, 1, DUR); za.adjustmentLayer = true; za.inPoint = Z[0]; za.outPoint = Z[1]; za.moveBefore(v);
  var tz = fx(za, "ADBE Geometry2"); try { tz.property("ADBE Geometry2-0003").setValue(Z[2] || 120); } catch (er) { log("zoom scale " + er); }
  if (Z[3]) try { var zy = Z[4] || 960; tz.property("ADBE Geometry2-0001").setValue([Z[3], zy]); tz.property("ADBE Geometry2-0002").setValue([Z[3], zy]); } catch (er) {} }
// ---------- gancho ----------
if (D.hookStyle == "none") { /* gancho feito por outra cena (ex.: estilo editorial) */ }
else if (D.hookStyle == "neon") {
  // degradê preto subindo de baixo + título em 2 linhas (branca pequena / gigante com brilho) entrando de lados opostos
  var hg = c.layers.addSolid(C.ink, "GANCHO degrade", W, H, 1, DUR); maskRect(hg, -300, 820, 1680, 1500, 520); hg.inPoint = 0; hg.outPoint = D.hookEnd + 0.4;
  K(pr(hg, "op"), [[0, 0], [0.3, 92], [D.hookEnd, 92], [D.hookEnd + 0.35, 0]]);
  K(pr(hg, "pos"), [[0, [540, 1500], 0, 90], [0.4, [540, 960], 90, 0]]);
  var h1 = txt(c, D.title[0], F.head, 96, C.cream, CJ, 10); h1.name = "GANCHO linha 1"; h1.inPoint = 0; h1.outPoint = D.hookEnd; h1.motionBlur = true;
  var r1 = h1.sourceRectAtTime(0.5, false), s1 = Math.min(100, 980 / r1.width * 100); pr(h1, "scl").setValue([s1, s1]);
  K(pr(h1, "pos"), [[0.05, [-700, 1170], 0, 100], [0.4, [540, 1170], 100, 0], [D.hookEnd - 0.25, [560, 1170], 0, 100], [D.hookEnd, [1700, 1170]]]);
  fx(h1, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 5, "ADBE Drop Shadow-0005": 20 });
  var h2 = txt(c, D.title[1], F.head, 230, C.gold, CJ, 0); h2.name = "GANCHO linha 2"; h2.inPoint = 0; h2.outPoint = D.hookEnd; h2.motionBlur = true;
  var r2 = h2.sourceRectAtTime(0.5, false), s2 = Math.min(100, 940 / r2.width * 100); pr(h2, "scl").setValue([s2, s2]);
  var y2 = 1170 + 60 + (r2.height * s2 / 100) / 2 + 40;
  K(pr(h2, "pos"), [[0.15, [1800, y2], 0, 100], [0.5, [540, y2], 100, 0], [D.hookEnd - 0.25, [520, y2], 0, 100], [D.hookEnd, [-700, y2]]]);
  fx(h2, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 210, "ADBE Drop Shadow-0004": 6, "ADBE Drop Shadow-0005": 14 }); var gl = fx(h2, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 150, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 34 }); try { gl.property("ADBE Drop Shadow-0001").setValue(C.gold); } catch (er) {}
  
  K(pr(h2, "op"), [[0.15, 0], [0.18, 100], [0.21, 40], [0.24, 100]]);
} else {
  var ht = line(c, D.title[0], F.head, 100, C.cream, 540, 215, 0.05, D.hookEnd, CJ, 10); fx(ht, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 5, "ADBE Drop Shadow-0005": 20 });
  chip(c, D.title[1], F.head, 100, C.ink, C.gold, 540, 330, 0.25, D.hookEnd, 26);
}
// tremido de câmera (no lugar do CC Shake): ajuste com Transform + wiggle por cima de tudo, nos trechos de D.shake
if (D.shake) for (var i = 0; i < D.shake.length; i++) { var Sh = D.shake[i];
  var sk = c.layers.addSolid(C.ink, "SHAKE " + Sh[0], W, H, 1, DUR); sk.adjustmentLayer = true; sk.inPoint = Sh[0]; sk.outPoint = Sh[1];
  var tsk = fx(sk, "ADBE Geometry2"); tsk.property("ADBE Geometry2-0002").expression = "wiggle(" + (Sh[3] || 7) + "," + (Sh[2] || 10) + ")";
  try { tsk.property("ADBE Geometry2-0003").setValue(104); } catch (er) {} }

// ---------- selos de nome ----------
for (var i = 0; i < D.tags.length; i++) { var T = D.tags[i];
  var TY = T[4] || D.tagY || 1090;
  var ch = chip(c, T[2], F.head, 66, C.ink, C.cream, 0, TY, T[0], T[1]);
  pr(ch.b, "pos").setValue([72 + ch.w / 2, TY]); pr(ch.t, "pos").setValue([72 + ch.w / 2, pr(ch.t, "pos").value[1]]);
  if (T[3]) { var tcl = line(c, T[3], F.semi, 46, T[5] ? hex(T[5]) : C.gold, 76, TY + 82, T[0] + 0.18, T[1], LJ, 40); if (T[5]) fx(tcl, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 230, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 18 }); } }

// ---------- frases de destaque (centro) ----------
for (var i = 0; i < D.lines.length; i++) { var Lx = D.lines[i];
  var col = Lx[3] == "gold" ? C.gold : (Lx[3] == "red" ? C.red : C.cream);
  if (D.lineStyle == "neon") { // estilo principal: texto gigante com brilho, entra com soco de escala + rotação, sai deslizando
    var l0 = Lx[0], l1 = Lx[1], nc = Lx[3] == "cream" ? C.cream : col;
    var nt = txt(c, Lx[2], F.head, 200, nc, CJ, 0); nt.name = "NEON " + Lx[2].substr(0, 18); nt.inPoint = l0; nt.outPoint = l1; nt.motionBlur = true;
    var nr = nt.sourceRectAtTime(l0 + 0.3, false), ns = Math.min(100, 960 / nr.width * 100); var ny = (D.neonY || 1240) - (nr.top + nr.height / 2) * ns / 100;
    K(pr(nt, "pos"), [[l0, [540, ny]], [l1 - 0.18, [540, ny], 0, 100], [l1, [1700, ny]]]);
    K(pr(nt, "scl"), [[l0, [ns * 2.2, ns * 2.2], 0, 92], [l0 + 0.14, [ns * 0.94, ns * 0.94], 92, 60], [l0 + 0.24, [ns, ns], 60, 0], [l1 - 0.18, [ns * 1.04, ns * 1.04]]]);
    K(pr(nt, "rot"), [[l0, -8, 0, 90], [l0 + 0.24, 0, 90, 0]]);
    K(pr(nt, "op"), [[l0, 0], [l0 + 0.04, 100], [l0 + 0.07, 35], [l0 + 0.1, 100]]);
    fx(nt, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 220, "ADBE Drop Shadow-0004": 6, "ADBE Drop Shadow-0005": 14 });
    var ng = fx(nt, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 150, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 34 }); try { ng.property("ADBE Drop Shadow-0001").setValue(nc); } catch (er) {}
  } else if (Lx[5]) { var cc = chip(c, Lx[2], F.head, Lx[4], Lx[3] == "red" ? C.cream : C.ink, col, 540, 1250, Lx[0], Lx[1], 28); }
  else { var ln = line(c, Lx[2], F.head, Lx[4], col, 540, 1250, Lx[0], Lx[1], CJ, 6); fx(ln, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 230, "ADBE Drop Shadow-0004": 6, "ADBE Drop Shadow-0005": 26 }); } }

// ---------- legendas palavra a palavra ----------
for (var i = 0; i < D.caps.length; i++) {
  var k = D.caps[i];
  var L = txt(c, k.text, (D.capFont && F[D.capFont]) || F.head, D.capSize || (D.heavy ? 104 : 92), C.cream, CJ, 12); pr(L, "pos").setValue([540, D.capY]); L.name = "LEG " + k.text.substr(0, 20);
  L.inPoint = k.tin; L.outPoint = k.tout;
  fx(L, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 230, "ADBE Drop Shadow-0004": 5, "ADBE Drop Shadow-0005": 10 }); if (D.maxWords == 1) fx(L, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 200, "ADBE Drop Shadow-0004": 0, "ADBE Drop Shadow-0005": 40 });
  var AN = L.property("ADBE Text Properties").property("ADBE Text Animators");
  var a1 = AN.addProperty("ADBE Text Animator"); a1.name = "entrada_palavra";
  var e1 = a1.property("ADBE Text Selectors").addProperty("ADBE Text Expressible Selector");
  try { e1.property("ADBE Text Range Type2").setValue(3); } catch (er) {}
  e1.property("ADBE Text Expressible Amount").expression = 'var T=' + k.T + ';var i=textIndex-1;var t=(i<T.length)?T[i]:0;linear(time,t,t+' + (D.maxWords == 1 ? '0.07' : '0.13') + ',100,0);';
  var p1 = a1.property("ADBE Text Animator Properties"); if (D.maxWords != 1) p1.addProperty("ADBE Text Opacity").setValue(0); p1.addProperty("ADBE Text Position 3D").setValue([0, D.maxWords == 1 ? 0 : 30, 0]);
  if (D.heavy) { p1.addProperty("ADBE Text Scale 3D").setValue(D.maxWords == 1 ? [140, 140, 100] : [175, 175, 100]); try { e1.property("ADBE Text Range Shape").setValue(1); } catch (er) {} }
  var a2 = AN.addProperty("ADBE Text Animator"); a2.name = "palavra_falada";
  var e2 = a2.property("ADBE Text Selectors").addProperty("ADBE Text Expressible Selector");
  try { e2.property("ADBE Text Range Type2").setValue(3); } catch (er) {}
  e2.property("ADBE Text Expressible Amount").expression = 'var T=' + k.T + ';var E=' + k.E + ';var i=textIndex-1;(i<T.length&&time>=T[i]&&time<E[i])?100:0;';
  a2.property("ADBE Text Animator Properties").addProperty("ADBE Text Fill Color").setValue(C.spoken || C.blue);
  if (k.kw) { var a3 = AN.addProperty("ADBE Text Animator"); a3.name = "palavra_chave";
    var e3 = a3.property("ADBE Text Selectors").addProperty("ADBE Text Expressible Selector");
    try { e3.property("ADBE Text Range Type2").setValue(3); } catch (er) {}
    e3.property("ADBE Text Expressible Amount").expression = 'var K=' + k.KW + ';(K[textIndex-1]==1)?100:0;';
    a3.property("ADBE Text Animator Properties").addProperty("ADBE Text Fill Color").setValue(C.blue); }
}

// ---------- motion pesado: palavras gigantes na tela inteira + cortinas ----------
if (D.slams) for (var i = 0; i < D.slams.length; i++) { var S = D.slams[i], s0 = S[0], s1 = S[1];
  var scol = S[3] == "red" ? C.red : (S[3] == "blue" ? C.blue : (S[3] == "gold" ? C.gold : C.cream));
  var ov = c.layers.addSolid(C.ink, "SLAM fundo", W, H, 1, DUR); ov.inPoint = s0; ov.outPoint = s1; K(pr(ov, "op"), [[s0, 0], [s0 + 0.06, 84], [s1 - 0.1, 84], [s1, 0]]);
  var bar = shapeRect(c, "SLAM barra", 1300, (S[4] || 250) * 0.16, 540, 960, scol, 0); bar.inPoint = s0; bar.outPoint = s1;
  var st = txt(c, S[2], F.head, S[4] || 250, C.cream, CJ, 0); var rr = st.sourceRectAtTime(s0 + 0.3, false);
  pr(st, "pos").setValue([540, 960 - (rr.top + rr.height / 2)]); st.name = "SLAM " + S[2].substr(0, 16); st.inPoint = s0; st.outPoint = s1; st.motionBlur = true;
  pr(bar, "pos").setValue([540, 960 + rr.height / 2 + (S[4] || 250) * 0.26]);
  K(pr(bar, "scl"), [[s0 + 0.08, [0, 100], 33, 10], [s0 + 0.3, [100, 100], 85, 33]]);
  K(pr(st, "scl"), [[s0, [280, 280], 33, 92], [s0 + 0.15, [100, 100], 92, 33], [s1, [110, 110]]]);
  K(pr(st, "op"), [[s0, 0], [s0 + 0.04, 100], [s1 - 0.08, 100], [s1, 0]]);
  pr(st, "pos").expression = 'var d=time-' + s0 + ';var a=(d>0&&d<0.45)?22*Math.exp(-d*9):0;add(value,[a*Math.sin(d*61),a*0.7*Math.cos(d*53)]);';
  fx(st, "ADBE Drop Shadow", { "ADBE Drop Shadow-0002": 220, "ADBE Drop Shadow-0004": 8, "ADBE Drop Shadow-0005": 30 });
  if (S[5]) { try { var an = st.property("ADBE Text Properties").property("ADBE Text Animators").addProperty("ADBE Text Animator"); an.name = "palavra_cor";
    var se = an.property("ADBE Text Selectors").addProperty("ADBE Text Expressible Selector"); try { se.property("ADBE Text Range Type2").setValue(3); } catch (er) {}
    se.property("ADBE Text Expressible Amount").expression = 'var K=[' + S[5].join(",") + '];(K[textIndex-1]==1)?100:0;';
    an.property("ADBE Text Animator Properties").addProperty("ADBE Text Fill Color").setValue(scol); } catch (er) {} }
  var gh = st.duplicate(); gh.moveAfter(st); gh.name = "SLAM eco"; try { gh.effect(1).remove(); } catch (er) {}
  pr(gh, "op").expression = 'value*0.22'; pr(gh, "scl").expression = 'var d=Math.max(0,time-' + s0 + ');var m=1+0.35*Math.exp(-d*5);[value[0]*m,value[1]*m]';
}
if (D.wipes) for (var i = 0; i < D.wipes.length; i++) { var Wp = D.wipes[i]; blockWipe(c, Wp[0], Wp[1] == "red" ? C.red : (Wp[1] == "blue" ? C.blue : C.gold), Wp[2] || 1); }

// ---------- tela final ----------
var t0 = D.speechEnd;
blockWipe(c, t0 - 0.2, C.gold, 1);
var fb = c.layers.addSolid(C.navy, "FINAL fundo", W, H, 1, DUR); fb.inPoint = t0; fb.outPoint = DUR;
marquee(c, D.ctaMarquee, F.head, 240, C.cream, 330, t0, DUR, 0, -1400, 8);
marquee(c, D.ctaMarquee, F.head, 240, C.cream, 1780, t0, DUR, -1600, -200, 8);
line(c, D.cta[0], F.bold, 64, C.gold, 540, 760, t0 + 0.1, null, CJ, 80);
line(c, D.cta[1], F.head, 150, C.cream, 540, 930, t0 + 0.25, null, CJ, 0);
if (D.cta[2]) line(c, D.cta[2], F.head, 150, C.cream, 540, 1080, t0 + 0.4, null, CJ, 0);
if (D.ctaOpts && D.ctaOpts.length) { // pergunta com 2 lados: a pessoa comenta escolhendo um
  for (var oi = 0; oi < D.ctaOpts.length; oi++) { var oc = chip(c, D.ctaOpts[oi], F.head, 78, oi ? C.cream : C.ink, oi ? C.red : C.gold, 540, 1170 + oi * 125, t0 + 0.6 + oi * 0.18, null, 34);
    var PUL2 = "var d=time-" + (t0 + 1.2 + oi * 0.5) + ";var s=(d>0)?100+4*Math.sin(d*6):value[0];[s,s]"; pr(oc.b, "scl").expression = PUL2; pr(oc.t, "scl").expression = PUL2; }
  line(c, "COMENTA O SEU LADO ↓", F.semi, 40, C.cream, 540, 1400, t0 + 1.0, null, CJ, 60);
} else {
var cta = chip(c, "COMENTA AQUI ↓", F.head, 84, C.ink, C.gold, 540, 1260, t0 + 0.7, null, 30);
var PUL = "var d=time-" + (t0 + 1.1) + ";var s=(d>0)?100+5*Math.sin(d*7):value[0];[s,s]"; pr(cta.b, "scl").expression = PUL; pr(cta.t, "scl").expression = PUL; }
line(c, D.brandLine, F.semi, 40, C.cream, 540, D.ctaOpts && D.ctaOpts.length ? 1470 : 1440, t0 + 0.5, null, CJ, 60);

// ---------- flash, áudio ----------
var fl = c.layers.addSolid(C.cream, "FLASH", W, H, 1, DUR); fl.blendingMode = BlendingMode.ADD;
pr(fl, "op").expression = 'var H=' + D.flashStr + ';var o=0;for(var i=0;i<H.length;i++){var d=time-H[i];if(d>=0)o=Math.max(o,22*Math.exp(-d*14));}o;';
if (D.music) { var ml = c.layers.add(imp(D.music, fAudio)); ml.name = "TRILHA"; try { ml.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([D.musicDb, D.musicDb]); } catch (e) {} ml.outPoint = DUR; ml.moveToEnd(); }
var sl = c.layers.add(sfx); sl.name = "SFX"; try { sl.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([-12, -12]); } catch (e) {} sl.moveToEnd(); bg.moveToEnd();

// ---------- fila de render (você renderiza) ----------
var rq = P.renderQueue.items.add(c), om = rq.outputModule(1), tpls = om.templates, pick = null;
for (var t = 0; t < tpls.length; t++) { if (/H\.264.*40/i.test(tpls[t]) && !pick) pick = tpls[t]; }
if (pick) om.applyTemplate(pick); om.file = new File(D.epDir + D.outDir + D.outName + ".mp4");
c.openInViewer();
P.save(EPF); log("salvo " + CNAME);
} catch (err) { log("ERRO linha " + err.line + ": " + err.toString()); }
