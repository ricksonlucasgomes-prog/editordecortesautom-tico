# Preparar pasta de cortes - chamado pelo clique direito do Windows ("Preparar pasta de cortes").
# Cria na pasta do episodio: CLAUDE.md, AGENTS.md, work\ESTADO.md, os atalhos "CONTINUAR EDICAO - Claude/Codex.bat" e os projetos vazios do Premiere (.prproj) e do After (.aep), copiados de modelos\.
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

# Projetos do Premiere e do After (copiados dos modelos vazios do kit). Nunca sobrescreve: se ja houver .prproj/.aep na pasta, deixa como esta.
# Nome: work\ep.json ("ep" para o Premiere, "aep" para o After) ou o nome da pasta.
$projetos = @()
if ($ok) {
  $nome = Split-Path $Pasta -Leaf; $aepNome = "$nome.aep"
  $epj = Join-Path $Pasta 'work\ep.json'
  if (Test-Path -LiteralPath $epj) {
    try { $e = Get-Content -LiteralPath $epj -Raw -Encoding UTF8 | ConvertFrom-Json
          if ($e.ep) { $nome = "$($e.ep)" }; if ($e.aep) { $aepNome = "$($e.aep)" } else { $aepNome = "$nome.aep" } } catch {}
  }
  foreach ($c in @(@('.prproj', "$nome.prproj", 'Premiere'), @('.aep', $aepNome, 'After'))) {
    $tem = @(Get-ChildItem -LiteralPath $Pasta -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq $c[0] })
    $modelo = Join-Path $KIT ('modelos\vazio' + $c[0])
    if ($tem.Count -gt 0) { $projetos += "$($c[2]): ja existia ($($tem[0].Name))" }
    elseif (Test-Path -LiteralPath $modelo) {
      try { Copy-Item -LiteralPath $modelo -Destination (Join-Path $Pasta $c[1]) -ErrorAction Stop; $projetos += "$($c[2]): criado $($c[1])" }
      catch { $projetos += "$($c[2]): NAO consegui criar ($_)" }
    } else { $projetos += "$($c[2]): falta o modelo $modelo" }
  }
}
try { Add-Content -LiteralPath "$KIT\preparar_pasta.log" -Value ("{0:yyyy-MM-dd HH:mm} | {1} | {2}" -f (Get-Date), $Pasta, $(if ($ok) { 'ok' } else { 'ERRO' })) } catch {}
if ($ok) {
  $aviso = "Pasta preparada para a edicao de cortes:`n$Pasta`n`nCriados: CLAUDE.md, AGENTS.md, work\ESTADO.md e os atalhos 'CONTINUAR EDICAO - Claude.bat' / 'Codex.bat'.`n`nProjetos:`n  " + ($projetos -join "`n  ") + "`n`nPara comecar: dois cliques em 'CONTINUAR EDICAO - Claude.bat'."
  if ($vid.Count -eq 0) { $aviso += "`n`nATENCAO: ainda nao ha video do episodio nesta pasta. Coloque o video antes de comecar." }
  Show-Aviso $aviso $false
} else {
  Show-Aviso "Nao consegui preparar a pasta:`n$Pasta`n`n$out" $true; exit 1
}
