# Abre o Claude (app Claude Desktop, aba Code) ou o Codex (app Codex Desktop, aba Code) na pasta do kit para DESENVOLVER o software (botao "Desenvolver" da aba Software do Painel).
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
$papel = "Suas regras de trabalho estao em D:\Kit Cortes\claude_papel.md: leia e siga. "
if ($Agente -eq 'codex') {
  # app Codex Desktop (aba Code) na pasta do kit; o app ENVIA o pedido sozinho (testado 2026-12-05)
  . "$KIT\claude_desktop.ps1"
  Open-CodexDesktop -Pasta $KIT -Pedido ($papel + $pedido)
  [Environment]::Exit(0)
} else {
  # app Claude Desktop (aba Code) na pasta do kit, o app ENVIA o pedido sozinho; lembrete e modo acceptEdits vao para .claude\settings.local.json
  . "$KIT\claude_desktop.ps1"
  Open-ClaudeDesktop -Pasta $KIT -Pedido ($papel + $pedido) -Configuracao "$KIT\claude_settings.json"
  [Environment]::Exit(0)   # fecha o terminal na hora: o trabalho segue no app
}
