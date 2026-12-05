@echo off
chcp 65001 >nul
rem MODELO: abre o Claude Code no app Claude Desktop (aba Code), nao no terminal.
rem Copie este arquivo para a pasta do projeto e de dois cliques: abre uma sessao nova ja nessa pasta.
rem PASTA: pasta do projeto (padrao: a pasta deste arquivo). PEDIDO: opcional; o app ENVIA o pedido sozinho (testado 2026-12-05).
rem Implementacao unica: D:\Kit Cortes\claude_desktop.ps1 (link claude://code/new?folder=...&q=...).
set "PASTA=%~dp0."
set "PEDIDO="
powershell -NoProfile -ExecutionPolicy Bypass -Command ". 'D:\Kit Cortes\claude_desktop.ps1'; Open-ClaudeDesktop -Pasta $env:PASTA -Pedido $env:PEDIDO -ModoPermissao ''"
