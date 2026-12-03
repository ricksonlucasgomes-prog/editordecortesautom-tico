# Abre o Claude ou o Codex na pasta do kit para DESENVOLVER o software (botao "Desenvolver" da aba Software do Painel).
# O pedido vem num arquivo (evita problema com aspas). Metodo obrigatorio: docs\METODO.md.
param([ValidateSet('codex','claude')][string]$Agente = 'claude', [string]$PedidoArquivo = '')
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$KIT = 'D:\Kit Cortes'
$Host.UI.RawUI.WindowTitle = "Kit Cortes - desenvolvimento ($Agente)"
$pedido = [IO.File]::ReadAllText($PedidoArquivo, [Text.Encoding]::UTF8).Trim()
Set-Location -LiteralPath $KIT
Write-Host ""
Write-Host "  =====  DESENVOLVER O KIT CORTES  ($Agente)  =====" -ForegroundColor Cyan
Write-Host "  $pedido" -ForegroundColor DarkGray
Write-Host ""
if ($Agente -eq 'codex') {
  codex --no-daemon --cd "$KIT" --sandbox danger-full-access --ask-for-approval on-request ("Suas regras de trabalho estao em D:\Kit Cortes\claude_papel.md: leia e siga. " + $pedido)
} else {
  claude "$pedido" --append-system-prompt-file "$KIT\claude_papel.md" --settings "$KIT\claude_settings.json" --permission-mode acceptEdits
}
