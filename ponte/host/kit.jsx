// kit.jsx — biblioteca da Ponte Kit (ExtendScript ES3), carregada no Premiere e no After (decisao docs/decisoes/0001).
// Funcoes publicas comecam com kit_ e devolvem uma STRING JSON {ok, dados} ou {ok:false, erro}
// (o ExtendScript nem sempre tem JSON nativo). Chamadas por POST /chamar (scripts/ponte.py).
// Recarregar sem reiniciar o programa: python scripts/ponte.py recarregar pr

function kit_json(v) {
    var t = typeof v, i, a;
    if (v === null || v === undefined) return 'null';
    if (t === 'number') return isFinite(v) ? String(Math.round(v * 100000) / 100000) : 'null';
    if (t === 'boolean') return v ? 'true' : 'false';
    if (t === 'string') {
        return '"' + v.replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\n/g, '\\n').replace(/\r/g, '\\r').replace(/\t/g, '\\t')
                  .replace(/[\x00-\x1f]/g, function (c) { return '\\u' + ('000' + c.charCodeAt(0).toString(16)).slice(-4); }) + '"';
    }
    if (v instanceof Array) {
        a = [];
        for (i = 0; i < v.length; i++) a.push(kit_json(v[i]));
        return '[' + a.join(',') + ']';
    }
    a = [];
    for (i in v) if (v.hasOwnProperty(i)) a.push(kit_json(String(i)) + ':' + kit_json(v[i]));
    return '{' + a.join(',') + '}';
}

function kit_ok(dados) { return kit_json({ ok: true, dados: dados }); }
function kit_erro(msg) { return kit_json({ ok: false, erro: String(msg) }); }

function kit_seq_por_id(id) {
    var s = app.project.sequences, i;
    for (i = 0; i < s.numSequences; i++) if (s[i].sequenceID === id || s[i].name === id) return s[i];
    return null;
}

function kit_fps(seq) {
    try { return Math.round(254016000000 / Number(seq.timebase) * 1000) / 1000; } catch (e) { return null; }
}

// Movimento (matchName "AE.ADBE Motion"; nome visivel muda com o idioma): escala e posicao em pixels
function kit_movimento(clip, w, h) {
    var c, i, p;
    for (i = 0; i < clip.components.numItems; i++) {
        c = clip.components[i];
        if (c.matchName === 'AE.ADBE Motion') {
            p = c.properties[0].getValue();       // posicao normalizada [x/w, y/h]
            return { x: Math.round(p[0] * w * 10) / 10, y: Math.round(p[1] * h * 10) / 10, escala: c.properties[1].getValue() };
        }
    }
    return null;
}

function kit_app() { return (typeof BridgeTalk !== 'undefined') ? BridgeTalk.appName : ''; }   // premierepro | aftereffects

function kit_info() {
    if (kit_app() === 'aftereffects') return kit_info_ae();
    try {
        var s = app.project.sequences, out = [], i, q;
        for (i = 0; i < s.numSequences; i++) {
            q = s[i];
            out.push({ nome: q.name, id: q.sequenceID, fps: kit_fps(q), largura: q.frameSizeHorizontal, altura: q.frameSizeVertical,
                       duracao: Math.round(Number(q.end) / 254016000000 * 1000) / 1000,
                       clipes_v1: q.videoTracks.numTracks ? q.videoTracks[0].clips.numItems : 0 });
        }
        return kit_ok({ versao: app.version, projeto: app.project.name, caminho: app.project.path, sequencias: out });
    } catch (e) { return kit_erro(e); }
}

function kit_clipes(seqId, faixa) {
    try {
        var q = kit_seq_por_id(seqId), out = [], cl, c, i, t;
        if (!q) return kit_erro('sequencia nao encontrada: ' + seqId);
        t = q.videoTracks[faixa || 0];
        for (i = 0; i < t.clips.numItems; i++) {
            c = t.clips[i];
            cl = { nome: c.name, inicio: c.start.seconds, fim: c.end.seconds, entrada: c.inPoint.seconds, saida: c.outPoint.seconds,
                   movimento: kit_movimento(c, q.frameSizeHorizontal, q.frameSizeVertical) };
            out.push(cl);
        }
        return kit_ok({ sequencia: q.name, clipes: out });
    } catch (e) { return kit_erro(e); }
}

// ---------- After Effects ----------
function kit_info_ae() {
    try {
        var out = [], i, it;
        for (i = 1; i <= app.project.numItems; i++) {
            it = app.project.item(i);
            if (it instanceof CompItem) out.push({ nome: it.name, id: it.id, fps: it.frameRate, largura: it.width, altura: it.height,
                                                   duracao: Math.round(it.duration * 1000) / 1000, camadas: it.numLayers });
        }
        return kit_ok({ versao: app.version, projeto: app.project.file ? app.project.file.name : '', caminho: app.project.file ? app.project.file.fsName : '', comps: out });
    } catch (e) { return kit_erro(e); }
}
