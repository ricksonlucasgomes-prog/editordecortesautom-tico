# Abre o Claude Code no app Claude Desktop (aba Code) e o Codex no app Codex Desktop, em vez do terminal.
# Uso (dot-source):  . "D:\Kit Cortes\claude_desktop.ps1"
#                    Open-ClaudeDesktop -Pasta 'D:\minha pasta' -Pedido 'o que fazer' [-Configuracao arq.json] [-PastasExtras 'D:\outra']
# Como funciona: o app registra o protocolo claude:// no Windows. O link
#   claude://code/new?folder=<pasta>&q=<pedido>
# abre uma sessao nova do Claude Code ja na pasta, e ja ENVIA o pedido (testado 2026-12-05: o app manda sozinho, sem Enter).
# O app nao aceita as opcoes do terminal (--settings, --permission-mode, --add-dir, --append-system-prompt-file),
# entao elas viram configuracao do projeto em <pasta>\.claude\settings.local.json, que o Claude Code le ao abrir a pasta:
#   -Configuracao ...... json no formato do settings do Claude Code (ex.: hooks); suas chaves de topo sao copiadas
#   -ModoPermissao ..... permissions.defaultMode (padrao acceptEdits, como o antigo --permission-mode acceptEdits)
#   -PastasExtras ...... permissions.additionalDirectories (como o antigo --add-dir)
# O resto do settings.local.json (permissoes "sempre permitir" que o app grava) e preservado.

$script:CLAUDE_PEDIDO_MAX = 14000   # o app corta o pedido do link em 14336 caracteres

function Set-ClaudeProjetoConfig {
  param([Parameter(Mandatory)][string]$Pasta, [string]$Configuracao = '', [string]$ModoPermissao = 'acceptEdits', [string[]]$PastasExtras = @())
  $dir = Join-Path $Pasta '.claude'
  $arq = Join-Path $dir 'settings.local.json'
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $cfg = New-Object PSObject
  if (Test-Path -LiteralPath $arq) {
    $txt = [IO.File]::ReadAllText($arq, [Text.Encoding]::UTF8)
    if ($txt.Trim()) { $cfg = $txt | ConvertFrom-Json }   # json invalido: para aqui, sem apagar o arquivo do usuario
  }
  if ($Configuracao -and (Test-Path -LiteralPath $Configuracao)) {
    $base = [IO.File]::ReadAllText($Configuracao, [Text.Encoding]::UTF8) | ConvertFrom-Json
    foreach ($p in $base.PSObject.Properties) { $cfg | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value -Force }
  }
  if (-not $cfg.PSObject.Properties['permissions']) { $cfg | Add-Member -NotePropertyName permissions -NotePropertyValue (New-Object PSObject) }
  $perm = $cfg.permissions
  if ($ModoPermissao) { $perm | Add-Member -NotePropertyName defaultMode -NotePropertyValue $ModoPermissao -Force }
  if ($PastasExtras.Count) {
    $atuais = @(); if ($perm.PSObject.Properties['additionalDirectories']) { $atuais = @($perm.additionalDirectories) }
    $todas = @($atuais + $PastasExtras | Where-Object { $_ } | Select-Object -Unique)
    $perm | Add-Member -NotePropertyName additionalDirectories -NotePropertyValue $todas -Force
  }
  [IO.File]::WriteAllText($arq, ($cfg | ConvertTo-Json -Depth 20), (New-Object Text.UTF8Encoding($false)))
}

function Get-ClaudeDesktopLink {
  param([Parameter(Mandatory)][string]$Pasta, [string]$Pedido = '')
  $link = 'claude://code/new?folder=' + [Uri]::EscapeDataString($Pasta)
  $p = $Pedido.Trim()
  if ($p.Length -gt $script:CLAUDE_PEDIDO_MAX) { $p = $p.Substring(0, $script:CLAUDE_PEDIDO_MAX) }
  if ($p) { $link += '&q=' + [Uri]::EscapeDataString($p) }
  return $link
}

function Open-ClaudeDesktop {
  param([Parameter(Mandatory)][string]$Pasta, [string]$Pedido = '', [string]$Configuracao = '',
        [string]$ModoPermissao = 'acceptEdits', [string[]]$PastasExtras = @())
  $Pasta = (Get-Item -LiteralPath $Pasta).FullName.TrimEnd('\')
  if ($Configuracao -or $ModoPermissao -or $PastasExtras.Count) {
    Set-ClaudeProjetoConfig -Pasta $Pasta -Configuracao $Configuracao -ModoPermissao $ModoPermissao -PastasExtras $PastasExtras
  }
  Start-Process (Get-ClaudeDesktopLink -Pasta $Pasta -Pedido $Pedido)
}

# ---------- Codex Desktop (app da OpenAI, aba Code) ----------
# O app registra o protocolo codex:// no Windows. A rota de conversa nova aceita a pasta (path, caminho absoluto) e o
# pedido (prompt), lidos do proprio app (OpenAI.Codex 26.1201, decisao docs/decisoes/0003):
#   codex://threads/new?path=<pasta>&prompt=<pedido>
# O Codex Desktop nao tem --add-dir/--sandbox do terminal: as permissoes ficam nas configuracoes do app.
function Get-CodexDesktopLink {
  param([Parameter(Mandatory)][string]$Pasta, [string]$Pedido = '')
  $link = 'codex://threads/new?path=' + [Uri]::EscapeDataString($Pasta)
  $p = $Pedido.Trim()
  if ($p.Length -gt $script:CLAUDE_PEDIDO_MAX) { $p = $p.Substring(0, $script:CLAUDE_PEDIDO_MAX) }
  if ($p) { $link += '&prompt=' + [Uri]::EscapeDataString($p) }
  return $link
}

function Open-CodexDesktop {
  param([Parameter(Mandatory)][string]$Pasta, [string]$Pedido = '')
  $Pasta = (Get-Item -LiteralPath $Pasta).FullName.TrimEnd('')
  Start-Process (Get-CodexDesktopLink -Pasta $Pasta -Pedido $Pedido)
}
