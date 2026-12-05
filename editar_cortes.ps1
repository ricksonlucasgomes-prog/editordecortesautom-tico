# Editar Cortes - abre o Claude (app Claude Desktop, aba Code) ou o Codex (app Codex Desktop, aba Code) pronto para editar um episodio de podcast.
#   sem parametros ........ menu: escolher o episodio e a tarefa
#   -Ep <pasta> ........... pula o menu do episodio
#   -Continuar ............ pula o menu da tarefa: retoma do PROXIMO PASSO de work\ESTADO.md
#   -SoPreparar ........... so cria/atualiza os arquivos de passagem na pasta do episodio (nao abre a IA)
#   -Tarefa 1..7 -Corte IGxx -Recado "..." -Direto ... usado pelo Painel de Cortes: abre sem perguntar nada no terminal
param(
  [ValidateSet('codex','claude')][string]$Agente = 'claude',
  [string]$Ep = '',
  [switch]$Continuar,
  [switch]$SoPreparar,
  [string]$Tarefa = '',
  [string]$Corte = '',
  [string]$Recado = '',
  [switch]$Direto,
  [switch]$Simular
)
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$KIT  = 'D:\Kit Cortes'
$BASE = 'D:\Podcast assego'
$PY   = 'C:\Users\ricks\AppData\Local\Programs\Python\Python312\python.exe'

# Claude e Codex abrem nos apps Desktop (regra do usuario: acompanhar pelo celular com o Remote Control):
# com o episodio ja escolhido, nada fica no terminal (nem menu, nem Enter).
# Este script se reabre escondido e fecha a janela visivel (vale para os .bat e para o Painel). So Start-Process
# -WindowStyle Hidden esconde de verdade: o "start" do cmd e o -WindowStyle Hidden do powershell ainda abrem aba no Windows Terminal.
$escondido = $env:KIT_ESCONDIDO -eq '1'
if ($Ep -and -not $escondido -and -not $Simular -and -not $SoPreparar) {
  $argv = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
  foreach ($p in $PSBoundParameters.GetEnumerator()) {
    if ($p.Value -is [switch]) { if ($p.Value) { $argv += "-$($p.Key)" } }
    else { $argv += "-$($p.Key)"; $argv += '"' + (([string]$p.Value) -replace '"', "'").TrimEnd('\') + '"' }
  }
  $env:KIT_ESCONDIDO = '1'
  Start-Process powershell -WindowStyle Hidden -ArgumentList $argv
  [Environment]::Exit(0)
}
$perguntar = -not $Direto -and -not $escondido   # escondido nao ha terminal: avisos viram caixa de mensagem
function Show-Caixa([string]$txt, [string]$botoes = 'OK') {
  Add-Type -AssemblyName System.Windows.Forms
  return [string][Windows.Forms.MessageBox]::Show($txt, 'Editar Cortes', $botoes, 'Warning')
}
$Host.UI.RawUI.WindowTitle = "Editar Cortes ($Agente)"
Clear-Host
Write-Host ""
Write-Host "  =====  EDITAR CORTES DE PODCAST  ($Agente)  =====" -ForegroundColor Cyan
Write-Host "  Antes: Premiere aberto (painel Edit Link ligado) e After Effects aberto." -ForegroundColor Yellow
Write-Host ""

# ---------- 1. escolher o episodio ----------
if ($Ep) {
  $ep = $Ep.Trim('"', ' ')
  if (Test-Path -LiteralPath $ep) { $ep = (Get-Item -LiteralPath $ep).FullName.TrimEnd('\') }
} else {
  # episodios = pastas que tem um .prproj ou um video .mp4 direto dentro (em D:\ e um nivel abaixo)
  $cand = @(Get-ChildItem -LiteralPath 'D:\' -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -notmatch '^\$|System Volume|Kit Cortes|Temp|msdownld' })
  $cand += @($cand | ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -Directory -ErrorAction SilentlyContinue })
  $cand = @($cand | Where-Object { $_.Name -notmatch 'Auto-Save|^Render$|^Rastreados$|^Cortes|^Brolls$|^Recursos$|^work$' -and $_.FullName -ne $BASE })
  $eps = @($cand | Where-Object { @(Get-ChildItem -LiteralPath $_.FullName -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.prproj', '.mp4' }).Count -gt 0 } |
           Sort-Object LastWriteTime -Descending | Select-Object -First 9)
  Write-Host "  EPISODIO:" -ForegroundColor White
  for ($i = 0; $i -lt $eps.Count; $i++) { Write-Host ("   {0}) {1}" -f ($i + 1), $eps[$i].FullName) }
  Write-Host "   0) outra pasta (digitar o caminho)"
  $r = Read-Host "  Numero"
  if ($r -match '^[1-9]$' -and [int]$r -le $eps.Count) { $ep = $eps[[int]$r - 1].FullName }
  else { $ep = (Read-Host "  Caminho da pasta do episodio").Trim('"', ' ').TrimEnd('\') }
}
if (-not (Test-Path -LiteralPath $ep)) {
  if ($escondido) { [void](Show-Caixa "Pasta nao encontrada:`n$ep"); exit }
  Write-Host "  Pasta nao encontrada: $ep" -ForegroundColor Red; Read-Host "  Enter para sair"; exit
}
$nome = Split-Path $ep -Leaf
New-Item -ItemType Directory -Force -Path (Join-Path $ep 'work') | Out-Null

# ---------- 2. arquivos de passagem na raiz do episodio (sempre) ----------
# CLAUDE.md / AGENTS.md: instrucoes para qualquer IA que abrir a pasta.
# work\ESTADO.md: onde paramos e qual e o PROXIMO PASSO (a IA atualiza a cada etapa).
# CONTINUAR EDICAO - Claude/Codex.bat: dois cliques e a IA abre ja no ponto em que paramos.
$ponte = @"
# Episodio de podcast - instrucoes para a IA que for editar
O manual completo esta em D:\Kit Cortes\AGENTS.md. LEIA-O INTEIRO antes de qualquer acao e siga-o a risca.
- Esta pasta ($ep) e a RAIZ do episodio: tudo o que for feito fica aqui dentro (work\, Rastreados\, Recursos\, Cortes\).
- ONDE PARAMOS: work\ESTADO.md (etapa atual, PROXIMO PASSO e situacao de cada corte). Leia primeiro.
- Ao fim de CADA etapa: atualize work\ESTADO.md (reescreva o PROXIMO PASSO) e acrescente uma linha em work\DIARIO.md (data/hora, corte, o que foi feito, arquivos, pendencias).
- Para retomar depois: dois cliques em "CONTINUAR EDICAO - Claude.bat" ou "CONTINUAR EDICAO - Codex.bat" nesta pasta.
- Regras aprendidas vao para a secao Aprendizados de D:\Kit Cortes\AGENTS.md.
- Python: $PY (rembg, numpy, pillow ja instalados; nao instale nada).
"@
$ag = Join-Path $ep 'AGENTS.md'
$cl = Join-Path $ep 'CLAUDE.md'
# reescreve as pontes antigas (sem a linha do ESTADO); preserva as que ja estao no modelo novo
foreach ($f in @($ag, $cl)) {
  $novo = if ($f -eq $cl) { "@D:/Kit Cortes/AGENTS.md`r`n`r`n" + $ponte } else { $ponte }
  if (-not (Test-Path -LiteralPath $f) -or -not (Select-String -LiteralPath $f -Pattern 'ESTADO.md' -Quiet)) {
    Set-Content -LiteralPath $f -Value $novo -Encoding UTF8
  }
}
$estado = Join-Path $ep 'work\ESTADO.md'
if (-not (Test-Path -LiteralPath $estado)) {
  $hoje = Get-Date -Format 'yyyy-MM-dd HH:mm'
  Set-Content -LiteralPath $estado -Encoding UTF8 -Value @"
# ESTADO DA EDICAO - $nome
Atualizado: $hoje

## Onde paramos
Etapa do FLUXO: 0 - preparacao do episodio (ainda nao ha work\ep.json nem transcricao).

## PROXIMO PASSO
Episodio novo: reconhecer o episodio com D:\Kit Cortes\scripts\midia.py <pasta> (se ele perguntar algo, pergunte ao usuario; perfil do cliente: perfil.py lista) e gravar work\ep.json com --perfil <cliente> --gravar, transcrever o episodio inteiro em segundo plano (transcrever_ep.py), conferir quanto do video tem tabelas/janelinhas do editor original, propor a lista de cortes (ate 60 s, gancho forte, inicio-meio-fim) e PARAR para o usuario aprovar.

## Cortes
| Corte | Titulo | Premiere | After | B-roll | QA | Render |
|---|---|---|---|---|---|---|
"@
}
foreach ($a in 'Claude', 'Codex') {
  $bat = Join-Path $ep "CONTINUAR EDICAO - $a.bat"
  # Os dois abrem no app Desktop (aba Code): o script se reabre escondido; -NoProfile so encurta o tempo da janela preta.
  $onde, $ps = "$a Desktop, aba Code", 'powershell -NoProfile'
  $txt = "@echo off`r`nchcp 65001 >nul`r`nrem Abre a IA ($onde) ja no ponto em que a edicao parou (work\ESTADO.md).`r`n$ps -ExecutionPolicy Bypass -File `"$KIT\editar_cortes.ps1`" -Agente $($a.ToLower()) -Ep `"%~dp0.`" -Continuar`r`n"
  [IO.File]::WriteAllText($bat, $txt, (New-Object Text.ASCIIEncoding))
}
# Painel de Cortes DESINSTALADO em 2026-12-05 (pedido do usuario): o lancador nao abre mais o painel.
# O codigo continua em painel\ caso o usuario queira retomar um dia.
if ($SoPreparar) { Write-Host "  Arquivos de passagem prontos em $ep" -ForegroundColor Green; exit }

# ---------- 3. trava: uma IA por vez neste episodio ----------
# work\.em_edicao.json guarda quem esta editando (agente, hora, numero da janela). Se a janela ainda existe, avisa.
$trava = Join-Path $ep 'work\.em_edicao.json'
if (Test-Path -LiteralPath $trava) {
  $t = $null
  try { $t = Get-Content -LiteralPath $trava -Raw -Encoding UTF8 | ConvertFrom-Json } catch {}
  $viva = $false
  if ($t -and $t.pid) {
    $p = Get-Process -Id ([int]$t.pid) -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -match 'powershell|pwsh') { $viva = $true }
  }
  if ($viva -and $escondido -and -not $Direto) {
    # pelo Painel (-Direto) a pergunta ja foi feita na pagina; pelo .bat ela vira caixa de mensagem
    $r = Show-Caixa ("Este episodio JA ESTA sendo editado pelo {0} desde {1} (outra janela aberta).`nDuas IAs no mesmo episodio estragam o trabalho uma da outra.`n`nAbrir o {2} mesmo assim?" -f $t.agente, $t.inicio, $Agente) 'YesNo'
    if ($r -ne 'Yes') { exit }
  } elseif ($viva -and $Direto) {
    Write-Host ("  ATENCAO: o {0} ja esta editando este episodio desde {1} em outra janela. Feche a outra antes de continuar." -f $t.agente, $t.inicio) -ForegroundColor Red
  } elseif ($viva) {
    Write-Host ""
    Write-Host ("  ATENCAO: este episodio JA ESTA sendo editado pelo {0} desde {1} (outra janela aberta)." -f $t.agente, $t.inicio) -ForegroundColor Red
    Write-Host "  Duas IAs no mesmo episodio estragam o trabalho uma da outra. Feche a outra janela primeiro." -ForegroundColor Red
    $r = Read-Host "  Abrir mesmo assim? (s/N)"
    if ($r -notmatch '^[sS]') { exit }
  }
  if (-not $Simular) { Remove-Item -LiteralPath $trava -Force -ErrorAction SilentlyContinue }
}

# ---------- 4. painel "onde paramos" e escolha da tarefa ----------
function Show-Estado {
  Write-Host ""
  Write-Host "  ----------  ONDE PARAMOS  ($nome)  ----------" -ForegroundColor Cyan
  $quando = (Get-Item -LiteralPath $estado).LastWriteTime
  Write-Host ("  ESTADO atualizado em {0:dd/MM HH:mm}" -f $quando) -ForegroundColor DarkGray
  $mostrar = $false; $n = 0
  foreach ($l in (Get-Content -LiteralPath $estado -Encoding UTF8)) {
    if ($l -match '^#{1,3} ') {
      $mostrar = ($l -match 'Onde paramos|XIMO PASSO|Cortes|Situa')
      if ($mostrar) { Write-Host ""; Write-Host ("  " + ($l -replace '^#+ ', '').ToUpper()) -ForegroundColor Yellow }
      continue
    }
    if ($mostrar -and $l.Trim() -and $l -notmatch '^\|[-| ]+\|$' -and $n -lt 45) { Write-Host ("  " + $l); $n++ }
  }
  Write-Host "  ---------------------------------------------" -ForegroundColor Cyan
}
function Read-Tarefa {
  Write-Host ""
  Write-Host "  O QUE VAMOS FAZER EM '$nome'?" -ForegroundColor White
  Write-Host "   1) Continuar de onde parou"
  Write-Host "   2) Episodio novo: transcrever e escolher os cortes"
  Write-Host "   3) Montar no Premiere os cortes que eu aprovei na lista"
  Write-Host "   4) Levar um corte aprovado para o After (motion completo)"
  Write-Host "   5) B-roll e objeto do gancho de um corte"
  Write-Host "   6) Melhorar um corte (analise de diretor de arte)"
  Write-Host "   7) Legenda do post (Instagram e TikTok) de um corte"
  return (Read-Host "  Numero").Trim()
}
$recado = $Recado.Trim()
if ($Tarefa) { $op = $Tarefa } elseif ($Continuar -or $escondido) { $op = '1' } else { $op = Read-Tarefa }
if ($Direto -and -not $escondido) { Show-Estado }
while ($perguntar -and ($op -eq '1' -or $op -eq '')) {
  $op = '1'
  Show-Estado
  Write-Host "  Enter = continuar daqui    N = deixar um recado para a IA    T = escolher outra tarefa" -ForegroundColor White
  $r = ([string](Read-Host "  Escolha")).Trim()
  if ($r -match '^[nN]') { $recado = (Read-Host "  Recado (uma linha)").Trim(); break }
  elseif ($r -match '^[tT]') { $op = Read-Tarefa }
  else { break }
}
$ig = $Corte.Trim().ToUpper()
if ($op -in '4','5','6','7' -and -not $ig) {
  if ($escondido) { [void](Show-Caixa "Esta tarefa precisa do corte (ex.: -Corte IG03)."); exit }
  $ig = (Read-Host "  Qual corte? (ex.: IG03)").Trim().ToUpper()
}

$base = "Episodio: $ep (pasta raiz: salve tudo aqui dentro). Leia o manual D:\Kit Cortes\AGENTS.md inteiro, depois work\ESTADO.md e work\DIARIO.md. Ao terminar a etapa, atualize work\ESTADO.md (novo PROXIMO PASSO e tabela dos cortes) e o DIARIO."
switch ($op) {
  '2' { $tarefa = "Episodio novo. Reconheca o episodio com D:\Kit Cortes\scripts\midia.py <pasta> (se ele perguntar qual video, projeto ou faixa de audio, me pergunte) e crie work\ep.json com --perfil <cliente> --gravar (perfil.py lista os clientes), transcreva o episodio inteiro em segundo plano (transcrever_ep.py), leia a transcricao e proponha os cortes: ate 60 s com a tela final, inicio, meio e fim, gancho forte. Me mostre a lista numerada com assunto, trecho e duracao de cada um. Nao monte nada. PARE." }
  '3' { $tarefa = "Os cortes da lista estao aprovados. Faca o PASSO 1 do manual: refina.py, conferir.py (leia cada texto e corrija emendas ruins), plan_pr.py e monte TODAS as sequencias verticais no Premiere (Higgsfield) e enquadre o rosto (Edit Link em lote). Confira 2 quadros por corte. Me mostre a lista final com duracao. PARE." }
  '4' { $tarefa = "O corte $ig esta aprovado no Premiere (posso ter feito ajustes). Faca o PASSO 3 do manual para o ${ig}: exportar o XML, xml_reframe, rastrear (em segundo plano; confira a duracao), transcrever (corte muleta no fim pelo speechEnd), mascaras, escrever a cfg na densidade do exemplos\IG01_cfg.json, gen.py $ig --run e qa.py $ig. Olhe TODAS as folhas, corrija o que estiver errado e me mostre o resultado. Sem B-roll ainda. PARE." }
  '5' { $tarefa = "Faca o PASSO 4 do manual para o ${ig}: proponha os B-rolls (momento, o que e dito, imagem, fonte, resolucao) e o objeto PNG do gancho. Use primeiro o que esta em Brolls e Recursos\Broll. Espere minha autorizacao antes de baixar. Depois: IGxx_broll.json, broll.py, qa.py e me mostre as folhas. PARE." }
  '6' { $tarefa = "Aja como diretor de arte. Olhe TODAS as folhas de conferencia do $ig (rode qa.py $ig se nao houver folhas recentes), compare com o padrao do manual e do IG01 de exemplo e me mostre uma lista numerada de melhorias (tempo, problema, solucao): gancho, trechos mortos, repeticoes, textos cortados, letras atras, variedade de cores e zooms, fluxos, climax, som. Espere eu aprovar, aplique, rode gen.py --run, broll.py e qa.py e me mostre. PARE." }
  '7' { $tarefa = "Escreva a legenda do post do $ig para Instagram e TikTok: curta, com gancho na 1a linha, pergunta para comentarios, creditos das imagens usadas (veja work\DIARIO.md e o IGxx_broll.json) e 4 a 6 hashtags. Salve em Cortes\$ig legenda do post.txt e me mostre." }
  default { $tarefa = "CONTINUAR DE ONDE PAROU. Em work\ESTADO.md esta a etapa atual e o PROXIMO PASSO. Confira rapidamente com o DIARIO e com o que existe no Premiere/After (o usuario pode ter mexido). Diga em uma ou duas linhas onde paramos e qual e o proximo passo, e EXECUTE SO esse passo, seguindo o manual. Se o proximo passo depende de aprovacao ou autorizacao do usuario (lista de cortes, montagem no Premiere, download de B-roll), pergunte antes. Ao terminar, atualize ESTADO e DIARIO e PARE." }
}
$prompt = "$base $tarefa"
if ($recado) { $prompt += " RECADO DO USUARIO para esta sessao (vale mais que o ESTADO se houver conflito): $recado" }
# recados deixados no Painel de Cortes (work\RECADOS.md, linhas "- [ ]" = ainda nao lidos pela IA)
$recFile = Join-Path $ep 'work\RECADOS.md'
if (Test-Path -LiteralPath $recFile) {
  $novos = @(Get-Content -LiteralPath $recFile -Encoding UTF8 | Where-Object { $_ -match '^\s*- \[ \]' } | ForEach-Object { ($_ -replace '^\s*- \[ \]\s*', '').Trim() })
  if ($novos.Count) { $prompt += " RECADOS DO USUARIO deixados no Painel (work\RECADOS.md; valem mais que o ESTADO; depois de cumprir, marque cada um como [x]): " + ($novos -join ' | ') }
}

# ---------- 5. checagem antes de abrir ----------
$avisos = @()
function Write-Check($ok, $txt, $dica) {
  if ($ok) { Write-Host "   [OK] $txt" -ForegroundColor Green }
  else { Write-Host "   [!!] $txt - $dica" -ForegroundColor Yellow; $script:avisos += "${txt}: $dica" }
}
Write-Host ""
Write-Host "  CHECAGEM:" -ForegroundColor White
Write-Check ([bool](Get-Process -Name 'Adobe Premiere Pro' -ErrorAction SilentlyContinue)) 'Premiere aberto' 'abra o Premiere com o projeto do episodio se a etapa precisar dele'
Write-Check ([bool](Get-Process -Name 'AfterFX' -ErrorAction SilentlyContinue)) 'After Effects aberto' 'abra o After Effects se a etapa for de motion (gen.py --run)'
$prj = @(Get-ChildItem -LiteralPath $ep -Filter '*.prproj' -File -ErrorAction SilentlyContinue)
Write-Check ($prj.Count -gt 0) 'Projeto do Premiere na pasta' 'nao ha .prproj na raiz do episodio'
$vid = @(Get-ChildItem -LiteralPath $ep -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.mp4', '.mov', '.mkv' })
Write-Check ($vid.Count -gt 0) 'Video do episodio na pasta' 'nao ha video na raiz do episodio'
$livre = 0
try { $livre = [math]::Round((Get-PSDrive -Name $ep.Substring(0, 1)).Free / 1GB) } catch {}
Write-Check ($livre -ge 20) ("Espaco livre no disco ({0} GB)" -f $livre) 'menos de 20 GB: libere espaco antes de rastrear ou renderizar'
Write-Check (Test-Path -LiteralPath $PY) 'Python do kit' "nao achei $PY"
if ($avisos.Count) {
  $prompt += " AVISOS DA CHECAGEM DE ABERTURA (resolva com o usuario antes do passo que depender disso): " + ($avisos -join '; ') + '.'
  Write-Host "  Avisos acima foram passados para a IA." -ForegroundColor Yellow
  if ($perguntar) { Write-Host "  Enter para seguir mesmo assim (ou feche a janela)." -ForegroundColor Yellow; Read-Host | Out-Null }
}

# ---------- 6. abrir a IA ----------
if ($Simular) { Write-Host ""; Write-Host "  [ENSAIO] pedido que iria para o ${Agente}:" -ForegroundColor Magenta; Write-Output $prompt; exit }
Set-Location -LiteralPath $ep
$papel = "Suas regras de trabalho estao em D:\Kit Cortes\claude_papel.md: leia e siga. "
if ($Agente -eq 'claude') {
  # Claude: app Claude Desktop (aba Code), ja na pasta do episodio; o app ENVIA o pedido sozinho (testado 2026-12-05).
  # O app nao aceita as opcoes do terminal; elas viram configuracao do episodio (.claude\settings.local.json):
  # o lembrete de ESTADO/DIARIO (claude_settings.json), o modo acceptEdits e a pasta do kit como pasta extra.
  # Sem trava: a sessao vive no app e nao ha janela para vigiar.
  try {
    . "$KIT\claude_desktop.ps1"
    Open-ClaudeDesktop -Pasta $ep -Pedido ($papel + $prompt) -Configuracao "$KIT\claude_settings.json" -PastasExtras $KIT
  } catch {
    if ($escondido) { [void](Show-Caixa "Nao consegui abrir o Claude Desktop:`n$_"); exit 1 }
    throw
  }
  if (-not $escondido) {
    Write-Host ""
    Write-Host "  Claude Desktop aberto (aba Code) em $ep." -ForegroundColor Green
    Write-Host "  O pedido ja foi ENVIADO sozinho: acompanhe no app ou pelo celular (Remote Control). Esta janela fecha sozinha." -ForegroundColor Cyan
    Start-Sleep -Seconds 6
  }
  [Environment]::Exit(0)
}
# Codex: app Codex Desktop (aba Code), ja na pasta do episodio; o app ENVIA o pedido sozinho (link codex://threads/new, testado 2026-12-05).
# Sem trava: a sessao vive no app. As permissoes do Codex ficam nas configuracoes do proprio app.
try {
  . "$KIT\claude_desktop.ps1"
  Open-CodexDesktop -Pasta $ep -Pedido ($papel + "Pasta do kit (scripts e manual): $KIT. " + $prompt)
} catch {
  if ($escondido) { [void](Show-Caixa "Nao consegui abrir o Codex Desktop:`n$_"); exit 1 }
  throw
}
if (-not $escondido) {
  Write-Host ""
  Write-Host "  Codex Desktop aberto (aba Code) em $ep." -ForegroundColor Green
  Write-Host "  O pedido ja foi ENVIADO sozinho: acompanhe no app. Esta janela fecha sozinha." -ForegroundColor Cyan
  Start-Sleep -Seconds 6
}
[Environment]::Exit(0)
