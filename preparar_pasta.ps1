# Preparar pasta de cortes - chamado pelo clique direito do Windows ("Preparar pasta de cortes").
# Cria na pasta do episodio: CLAUDE.md, AGENTS.md, work\ESTADO.md e os atalhos "CONTINUAR EDICAO - Claude/Codex.bat".
# Mostra um aviso no fim. -Silencioso: sem aviso (para testes).
param([string]$Pasta = '', [switch]$Silencioso)
$KIT = 'D:\Kit Cortes'
$Pasta = $Pasta.Trim('"', ' ').TrimEnd('\')
function Show-Aviso($txt, $erro) {
  if ($Silencioso) { Write-Output $txt; return }
  Add-Type -AssemblyName System.Windows.Forms
  $ico = if ($erro) { 'Error' } else { 'Information' }
  [void][Windows.Forms.MessageBox]::Show($txt, 'Kit Cortes', 'OK', $ico)
}
if (-not $Pasta -or -not (Test-Path -LiteralPath $Pasta -PathType Container)) { Show-Aviso "Pasta nao encontrada:`n$Pasta" $true; exit 1 }
$vid = @(Get-ChildItem -LiteralPath $Pasta -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.mp4', '.mov', '.mkv' })
try {
  $out = & powershell -NoProfile -ExecutionPolicy Bypass -File "$KIT\editar_cortes.ps1" -Ep $Pasta -SoPreparar 2>&1 | Out-String
} catch { $out = "$_" }
$ok = (Test-Path -LiteralPath (Join-Path $Pasta 'CONTINUAR EDICAO - Claude.bat')) -and (Test-Path -LiteralPath (Join-Path $Pasta 'work\ESTADO.md'))
try { Add-Content -LiteralPath "$KIT\preparar_pasta.log" -Value ("{0:yyyy-MM-dd HH:mm} | {1} | {2}" -f (Get-Date), $Pasta, $(if ($ok) { 'ok' } else { 'ERRO' })) } catch {}
if ($ok) {
  $aviso = "Pasta preparada para a edicao de cortes:`n$Pasta`n`nCriados: CLAUDE.md, AGENTS.md, work\ESTADO.md e os atalhos 'CONTINUAR EDICAO - Claude.bat' / 'Codex.bat'.`n`nPara comecar: dois cliques em 'CONTINUAR EDICAO - Claude.bat'."
  if ($vid.Count -eq 0) { $aviso += "`n`nATENCAO: ainda nao ha video do episodio nesta pasta. Coloque o video antes de comecar." }
  Show-Aviso $aviso $false
} else {
  Show-Aviso "Nao consegui preparar a pasta:`n$Pasta`n`n$out" $true; exit 1
}
