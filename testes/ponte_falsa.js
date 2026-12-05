// Premiere FALSO para testar a Ponte Kit sem a Adobe: roda ponte/client/servidor.js e ponte/host/kit.jsx no Node.
// Usado por testes/test_ponte.py (porta em KIT_PONTE_PORTA, token em LOCALAPPDATA).
var fs = require('fs'), path = require('path'), vm = require('vm');
var KIT = path.join(__dirname, '..');

function clipe(nome, ini, fim, ent, x, y, esc) {
  return { name: nome, start: { seconds: ini }, end: { seconds: fim }, inPoint: { seconds: ent }, outPoint: { seconds: ent + fim - ini },
           components: { numItems: 2, 0: { matchName: 'AE.ADBE Opacity' },
                         1: { matchName: 'AE.ADBE Motion', properties: [{ getValue: function () { return [x, y]; } }, { getValue: function () { return esc; } }] } } };
}
var ig01 = { name: 'IG01', sequenceID: 'seq-ig01', timebase: '8467200000', frameSizeHorizontal: 1080, frameSizeVertical: 1920,
             audioTracks: { numTracks: 0 },
             end: String(254016000000 * 48), videoTracks: { numTracks: 1, 0: { clips: { numItems: 2,
               0: clipe('ep.mp4', 0, 1.29, 7621.05, 0.5, 0.675, 240), 1: clipe('ep.mp4', 1.29, 4.76, 7637.13, 0.42, 0.675, 240) } } } };
global.app = { version: '27.0.0', project: { name: '#11.prproj', path: 'D:\\ep\\#11.prproj', sequences: { numSequences: 1, 0: ig01 } } };
global.BridgeTalk = { appName: 'premierepro' };
global.CARREGADOS = [];
global.File = function (p) { this.fsName = p; };
global.File.prototype.open = function () { return true; };
global.File.prototype.read = function () { CARREGADOS.push(this.fsName); return fs.readFileSync(this.fsName, 'utf8'); };
global.File.prototype.close = function () {};
global.$ = { evalFile: function (f) { CARREGADOS.push(f.fsName); }, global: global };
vm.runInThisContext(fs.readFileSync(path.join(KIT, 'ponte', 'host', 'kit.jsx'), 'utf8'));

global.window = { __adobe_cep__: {
  getHostEnvironment: function () { return JSON.stringify({ appName: 'PPRO', appVersion: '27.0.0' }); },
  getSystemPath: function () { return 'file:///C:/Users/teste/kit.ponte'; },
  evalScript: function (s, cb) {
    if (s.indexOf('DEMORA') >= 0) return;                     // simula o Premiere travado num dialogo
    setTimeout(function () { var r; try { r = (0, eval)(s); } catch (e) { r = 'EvalScript error.'; } cb(r); }, 5);
  } } };
require(path.join(KIT, 'ponte', 'client', 'servidor.js'));
