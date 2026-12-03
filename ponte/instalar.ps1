# Instala (ou atualiza) a Ponte Kit para o usuario atual, sem administrador:
# copia D:\Kit Cortes\ponte -> %APPDATA%\Adobe\CEP\extensions\kit.ponte e confere a permissao de extensao sem assinatura.
# Depois: abrir (ou reiniciar) o Premiere/After. Mudou so ponte\host\kit.jsx? Nao precisa reinstalar: python scripts\ponte.py recarregar pr
$ErrorActionPreference = 'Stop'
$orig = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = Join-Path $env:APPDATA 'Adobe\CEP\extensions\kit.ponte'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
robocopy $orig $dest /MIR /XF instalar.ps1 /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "falhou ao copiar ($LASTEXITCODE)" }
$faltou = @()
foreach ($v in 11..14) {
  $k = "HKCU:\Software\Adobe\CSXS.$v"
  $atual = (Get-ItemProperty -Path $k -Name PlayerDebugMode -ErrorAction SilentlyContinue).PlayerDebugMode
  if ("$atual" -ne '1') { New-Item -Path $k -Force | Out-Null; Set-ItemProperty -Path $k -Name PlayerDebugMode -Value '1'; $faltou += $v }
}
Write-Output ("Ponte Kit instalada em $dest" + $(if ($faltou) { " (liguei extensao sem assinatura no CSXS $($faltou -join ','))" } else { '' }))
