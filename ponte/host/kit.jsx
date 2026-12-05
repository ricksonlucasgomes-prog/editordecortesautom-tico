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

// ---------- Premiere: montagem (decisao 0001, Fase 1) ----------
// Tempo sempre em QUADROS inteiros convertidos para ticks (254016000000 por segundo): 30 fps = 8467200000 ticks por quadro,
// 29,97 = 8475667200. Sem arredondamento do Premiere e sem o truque de 1/4 de quadro do Edit Link.
var KIT_TPS = 254016000000;

function kit_ticks(quadro, fpsNum, fpsDen) {           // quadro * TPS * den / num, exato em inteiro (string)
    var t = quadro * (KIT_TPS / fpsNum) * fpsDen;
    return String(Math.round(t));
}

function kit_projeto_ok(caminho) {                     // so grava no projeto esperado
    var a = String(app.project.path).replace(/\\/g, '/').toLowerCase(), b = String(caminho || '').replace(/\\/g, '/').toLowerCase();
    return b !== '' && a === b;
}

function kit_item_por_midia(midia) {                   // acha o item do projeto pelo caminho do arquivo (busca em todas as pastas)
    var alvo = String(midia).replace(/\\/g, '/').toLowerCase();
    function busca(pasta) {
        var i, it, r;
        for (i = 0; i < pasta.children.numItems; i++) {
            it = pasta.children[i];
            if (it.type === 2) { r = busca(it); if (r) return r; }                 // 2 = pasta (bin)
            else {
                try { if (String(it.getMediaPath()).replace(/\\/g, '/').toLowerCase() === alvo) return it; } catch (e) {}
            }
        }
        return null;
    }
    return busca(app.project.rootItem);
}

function kit_importar(projeto, midia) {
    try {
        if (!kit_projeto_ok(projeto)) return kit_erro('projeto aberto nao e o esperado: ' + app.project.path);
        var it = kit_item_por_midia(midia);
        if (!it) {
            if (!new File(midia).exists) return kit_erro('video nao encontrado: ' + midia);
            app.project.importFiles([midia], true, app.project.rootItem, false);
            it = kit_item_por_midia(midia);
        }
        if (!it) return kit_erro('nao consegui importar ' + midia);
        return kit_ok({ id: it.nodeId, nome: it.name });
    } catch (e) { return kit_erro(e); }
}

function kit_movimento_set(clip, w, h, x, y, escala) {
    var c, i;
    for (i = 0; i < clip.components.numItems; i++) {
        c = clip.components[i];
        if (c.matchName === 'AE.ADBE Motion') {
            c.properties[1].setValue(escala, true);
            c.properties[0].setValue([x / w, y / h], true);
            return true;
        }
    }
    return false;
}

// Clona a sequencia modelo ou devolve a existente. Com retomar, devolve a ocupada sem tocar nos clipes.
function kit_sequencia(projeto, modelo, nome, retomar) {
    try {
        if (!kit_projeto_ok(projeto)) return kit_erro('projeto aberto nao e o esperado: ' + app.project.path);
        var s = kit_seq_por_id(nome), m, antes, i, t, n, iguais;
        if (s) {
            if (retomar) {
                iguais = 0;
                for (i = 0; i < app.project.sequences.numSequences; i++)
                    if (app.project.sequences[i].name === nome) iguais++;
                if (iguais > 1) return kit_erro('ha mais de uma sequencia chamada "' + nome + '": confira antes de retomar');
            }
            n = 0;
            for (i = 0; i < s.videoTracks.numTracks; i++) n += s.videoTracks[i].clips.numItems;
            for (i = 0; i < s.audioTracks.numTracks; i++) n += s.audioTracks[i].clips.numItems;
            if (n && !retomar) return kit_erro('a sequencia "' + nome + '" ja existe e tem ' + n + ' clipes: nao monto por cima (use outro nome/versao)');
            return kit_ok({ id: s.sequenceID, nome: s.name, nova: false, clipes: n });
        }
        m = kit_seq_por_id(modelo);
        if (!m) return kit_erro('sequencia modelo nao encontrada: ' + modelo);
        // A lista de sequencias NAO esta em ordem de criacao: a copia nova e achada pelo id que nao existia antes
        // (2026-12-05: pegar "a ultima" renomeou e esvaziou uma sequencia que ja existia, na copia de teste).
        antes = {};
        for (i = 0; i < app.project.sequences.numSequences; i++) antes[app.project.sequences[i].sequenceID] = true;
        m.clone();
        s = null; n = 0;
        for (i = 0; i < app.project.sequences.numSequences; i++)
            if (!antes[app.project.sequences[i].sequenceID]) { s = app.project.sequences[i]; n++; }
        if (!s || n !== 1) return kit_erro('o Premiere nao clonou a sequencia modelo (novas: ' + n + ')');
        s.name = nome;
        for (i = 0; i < s.videoTracks.numTracks; i++) { t = s.videoTracks[i]; while (t.clips.numItems) t.clips[0].remove(false, false); }
        for (i = 0; i < s.audioTracks.numTracks; i++) { t = s.audioTracks[i]; while (t.clips.numItems) t.clips[0].remove(false, false); }
        return kit_ok({ id: s.sequenceID, nome: s.name, nova: true, clipes: 0 });
    } catch (e) { return kit_erro(e); }
}

// Monta os pedacos na faixa 1 (video + audio ligados) em quadros exatos e enquadra cada um.
// pedacos: [{fi, fo, x}] (quadro de entrada/saida na fonte, posicao x na tela 1080x1920); fps = [num, den]
function kit_montar(projeto, seqId, itemId, fps, pedacos, escala, y) {
    try {
        if (!kit_projeto_ok(projeto)) return kit_erro('projeto aberto nao e o esperado: ' + app.project.path);
        var s = kit_seq_por_id(seqId), it = null, i, at = 0, p, vt, antes, c, w, h, feitos = [];
        if (!s) return kit_erro('sequencia nao encontrada: ' + seqId);
        vt = s.videoTracks[0];
        if (vt.clips.numItems || (s.audioTracks.numTracks && s.audioTracks[0].clips.numItems))
            return kit_erro('a sequencia ja tem clipes: nao monto por cima (evita duplicar)');
        (function acha(pasta) {
            var k, x;
            for (k = 0; k < pasta.children.numItems && !it; k++) {
                x = pasta.children[k];
                if (x.type === 2) acha(x); else if (x.nodeId === itemId) it = x;
            }
        })(app.project.rootItem);
        if (!it) return kit_erro('video nao encontrado no projeto: ' + itemId);
        w = s.frameSizeHorizontal; h = s.frameSizeVertical;
        for (i = 0; i < pedacos.length; i++) {
            p = pedacos[i];
            it.setInPoint(kit_ticks(p.fi, fps[0], fps[1]), 4);
            it.setOutPoint(kit_ticks(p.fo, fps[0], fps[1]), 4);
            antes = vt.clips.numItems;
            vt.overwriteClip(it, kit_ticks(at, fps[0], fps[1]));
            if (vt.clips.numItems !== antes + 1) return kit_erro('pedaco ' + (i + 1) + ' nao entrou na sequencia');
            c = vt.clips[vt.clips.numItems - 1];
            kit_movimento_set(c, w, h, p.x, y, escala);
            feitos.push(c.nodeId);
            at += p.fo - p.fi;
        }
        try { it.clearInPoint(); it.clearOutPoint(); } catch (e2) {}
        return kit_ok({ sequencia: s.name, clipes: feitos.length, quadros: at, audio: s.audioTracks.numTracks ? s.audioTracks[0].clips.numItems : 0 });
    } catch (e) { return kit_erro(e); }
}

function kit_salvar(projeto) {
    try {
        if (!kit_projeto_ok(projeto)) return kit_erro('projeto aberto nao e o esperado: ' + app.project.path);
        app.project.save();
        return kit_ok({ salvo: app.project.path });
    } catch (e) { return kit_erro(e); }
}

// Abre a sequencia na linha do tempo (o usuario ja cai no corte para assistir). Nao muda nada no projeto.
function kit_abrir(projeto, seqId) {
    try {
        if (!kit_projeto_ok(projeto)) return kit_erro('projeto aberto nao e o esperado: ' + app.project.path);
        var s = kit_seq_por_id(seqId);
        if (!s) return kit_erro('sequencia nao encontrada: ' + seqId);
        app.project.openSequence(s.sequenceID);
        app.project.activeSequence = s;
        return kit_ok({ aberta: s.name, id: s.sequenceID });
    } catch (e) { return kit_erro(e); }
}

// Leitura completa para conferir: video e audio da faixa 1 em quadros, com enquadramento
function kit_montagem(seqId, fpsNum, fpsDen) {
    try {
        var s = kit_seq_por_id(seqId), out = { video: [], audio: [] }, i, c, tpq = KIT_TPS / fpsNum * fpsDen, q;
        if (!s) return kit_erro('sequencia nao encontrada: ' + seqId);
        q = function (t) { return Math.round(Number(t.ticks) / tpq * 1000) / 1000; };
        for (i = 0; i < s.videoTracks[0].clips.numItems; i++) {
            c = s.videoTracks[0].clips[i];
            out.video.push({ id: c.nodeId, ini: q(c.start), fim: q(c.end), ent: q(c.inPoint), sai: q(c.outPoint),
                             mov: kit_movimento(c, s.frameSizeHorizontal, s.frameSizeVertical) });
        }
        for (i = 0; i < (s.audioTracks.numTracks ? s.audioTracks[0].clips.numItems : 0); i++) {
            c = s.audioTracks[0].clips[i];
            out.audio.push({ id: c.nodeId, ini: q(c.start), fim: q(c.end), ent: q(c.inPoint), sai: q(c.outPoint) });
        }
        out.nome = s.name; out.id = s.sequenceID; out.largura = s.frameSizeHorizontal; out.altura = s.frameSizeVertical;
        out.fps = kit_fps(s);
        return kit_ok(out);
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
