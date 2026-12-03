// Ponte Kit — servidor local dentro do Premiere/After (CEP com Node). So aceita 127.0.0.1 e exige token.
//   GET  /ping                         -> {ok, app, versao, porta, ponte}
//   POST /eval    {script, tempo_ms}   -> executa ExtendScript e devolve {ok, resultado}
//   POST /chamar  {funcao, args}       -> chama uma funcao kit_* da biblioteca (host/kit.jsx) e devolve {ok, dados}
//   POST /recarregar {arquivo}         -> recarrega a biblioteca (padrao: a da extensao) sem reiniciar o programa
// Token: %LOCALAPPDATA%\PainelCortes\ponte_token.txt (o mesmo para Premiere, After e o kit).
// Testes: testes/test_ponte.py roda este arquivo no Node com um falso __adobe_cep__.
(function () {
  var VERSAO = '0.1.0';
  var http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
  var cep = window.__adobe_cep__;
  var env = JSON.parse(cep.getHostEnvironment());
  var app = env.appName;                                    // PPRO ou AEFT
  var porta = Number(process.env.KIT_PONTE_PORTA) || ({ PPRO: 8770, AEFT: 8771 })[app] || 8779;
  var pasta = path.join(process.env.LOCALAPPDATA || os.tmpdir(), 'PainelCortes');
  var arqToken = path.join(pasta, 'ponte_token.txt');
  var TOKEN;
  try { fs.mkdirSync(pasta, { recursive: true }); } catch (e) {}
  try { TOKEN = fs.readFileSync(arqToken, 'utf8').trim(); } catch (e) {}
  if (!TOKEN || TOKEN.length < 16) {
    TOKEN = require('crypto').randomBytes(16).toString('hex');
    fs.writeFileSync(arqToken, TOKEN, 'utf8');
  }
  var extensao = '';
  try { extensao = decodeURI(String(cep.getSystemPath('extension'))).replace(/^file:\/{2,3}/, ''); } catch (e) {}
  var LOG = [], estado = 'ligando';

  function registra(t) {
    LOG.push(new Date().toTimeString().slice(0, 8) + '  ' + t);
    if (LOG.length > 40) LOG.shift();
    if (window.kitMostra) window.kitMostra(estado, porta, LOG);
  }

  // embrulha o script: erro vira texto "KIT_ERRO: ..." em vez do generico "EvalScript error."
  function embrulha(src) {
    return '(function(){try{var __r = eval(' + JSON.stringify(src) + ');return (__r === undefined ? "" : String(__r));}' +
           'catch(e){return "KIT_ERRO: " + e.toString() + (e.line ? " (linha " + e.line + ")" : "");}})()';
  }

  function avalia(src, ms, cb) {
    var feito = false;
    var tm = setTimeout(function () {
      if (!feito) { feito = true; cb('tempo esgotado (' + Math.round(ms / 1000) + ' s): o programa pode estar com uma janela aberta'); }
    }, ms);
    cep.evalScript(embrulha(src), function (r) {
      if (feito) return;
      feito = true; clearTimeout(tm);
      r = (r === undefined || r === null) ? '' : String(r);
      if (r === 'EvalScript error.') return cb('erro no script');
      if (r.indexOf('KIT_ERRO: ') === 0) return cb(r.slice(10));
      cb(null, r);
    });
  }

  function responde(res, cod, obj) {
    res.writeHead(cod, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(JSON.stringify(obj));
  }

  var srv = http.createServer(function (req, res) {
    var u = req.url.split('?')[0];
    if (req.method === 'GET' && u === '/ping') {
      return responde(res, 200, { ok: true, app: app, versao: env.appVersion, porta: porta, ponte: 'kit.ponte', versao_ponte: VERSAO });
    }
    if (req.method !== 'POST') return responde(res, 404, { ok: false, erro: 'nao achei' });
    var origem = req.headers.origin;
    if (origem && !/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origem)) return responde(res, 403, { ok: false, erro: 'origem recusada' });
    if (req.headers['x-token'] !== TOKEN) return responde(res, 403, { ok: false, erro: 'token invalido' });
    var corpo = '';
    req.setEncoding('utf8');
    req.on('data', function (c) { corpo += c; if (corpo.length > 8e6) req.destroy(); });
    req.on('end', function () {
      var d, src;
      try { d = JSON.parse(corpo || '{}'); } catch (e) { return responde(res, 400, { ok: false, erro: 'pedido invalido' }); }
      if (u === '/eval') {
        src = String(d.script || '');
      } else if (u === '/chamar') {
        if (!/^kit_\w+$/.test(d.funcao || '')) return responde(res, 400, { ok: false, erro: 'funcao invalida' });
        src = d.funcao + '(' + (d.args || []).map(function (a) { return JSON.stringify(a); }).join(',') + ')';
      } else if (u === '/recarregar') {
        var arq = String(d.arquivo || path.join(extensao, 'host', 'kit.jsx')).replace(/\\/g, '/');
        src = '$.evalFile(new File(' + JSON.stringify(arq) + ')); "ok"';
      } else {
        return responde(res, 404, { ok: false, erro: 'nao achei' });
      }
      var ms = Math.min(600000, Number(d.tempo_ms) || 120000), t0 = Date.now();
      avalia(src, ms, function (erro, r) {
        var seg = ((Date.now() - t0) / 1000).toFixed(1) + ' s';
        if (erro) { registra(u + ' ERRO ' + erro.slice(0, 80) + ' (' + seg + ')'); return responde(res, 200, { ok: false, erro: erro }); }
        if (u === '/chamar') {
          var j = null;
          try { j = JSON.parse(r); } catch (e) {}
          if (j && j.ok === false) { registra(d.funcao + ' ERRO ' + String(j.erro).slice(0, 80)); return responde(res, 200, { ok: false, erro: j.erro }); }
          registra(d.funcao + ' ok (' + seg + ')');
          return responde(res, 200, { ok: true, dados: j && j.ok ? j.dados : (j === null ? r : j) });
        }
        registra(u + ' ok (' + seg + ')');
        responde(res, 200, { ok: true, resultado: r });
      });
    });
  });
  srv.on('error', function (e) {
    estado = e.code === 'EADDRINUSE' ? 'ja ligada (outra janela da Ponte)' : 'erro: ' + e.message;
    registra(estado);
  });
  srv.listen(porta, '127.0.0.1', function () { estado = 'ligada'; registra('Ponte ligada na porta ' + porta + ' (' + app + ' ' + env.appVersion + ')'); });
  window.kitPonte = { porta: porta, app: app, log: LOG, estado: function () { return estado; } };
})();
