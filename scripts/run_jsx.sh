#!/usr/bin/env bash
# Executa um .jsx no After Effects JÁ ABERTO e espera o arquivo de log que o script grava.
# Uso: bash run_jsx.sh caminho/script.jsx caminho/log.txt [timeout_s]
# prefere a versão normal (mais nova); Beta só como reserva
AE="$(ls -d /c/Program\ Files/Adobe/Adobe\ After\ Effects\ 20*/Support\ Files/AfterFX.exe 2>/dev/null | sort | tail -1)"
[ -x "$AE" ] || AE="/c/Program Files/Adobe/Adobe After Effects (Beta)/Support Files/AfterFX (Beta).exe"
rm -f "$2"; ( "$AE" -r "$(cygpath -w "$1")" & )
for i in $(seq 1 ${3:-240}); do [ -f "$2" ] && break; sleep 1; done
cat "$2" 2>/dev/null || echo "sem log — o AE pode estar com um diálogo aberto"
