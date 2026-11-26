# Bot de ligas de LoL para Discord

Bot que organiza ligas de League of Legends em pontos corridos dentro de servidores de Discord. Os resultados são registrados manualmente pelo organizador.

## Instalação

```bash
pip install -r requirements.txt
```

## Criar o bot no portal do Discord

1. Acesse https://discord.com/developers/applications e crie uma aplicação.
2. Na aba **Bot**, gere um token e guarde-o.
3. Na aba **OAuth2 → URL Generator**, marque `bot` e `applications.commands`, e permissões básicas de leitura e envio de mensagens.
4. Abra a URL gerada e adicione o bot ao seu servidor de teste.

## Executar

Linux ou macOS:

```bash
export DISCORD_TOKEN="seu-token"
PYTHONPATH=src python -m liga
```

Windows (PowerShell):

```powershell
$env:DISCORD_TOKEN="seu-token"
$env:PYTHONPATH="src"
python -m liga
```

Os dados ficam no arquivo indicado por `LIGA_DB` (padrão: `liga.db`).

## Comandos

- `/liga_criar nome` cria uma liga. Quem cria vira o organizador.
- `/liga_entrar nome invocador` entra em uma liga.
- `/liga_adicionar liga invocador` adiciona um jogador sem Discord (só o organizador).
- `/agendar liga rodada jogador_a jogador_b` agenda uma partida (só o organizador).
- `/resultado liga rodada jogador_a jogador_b vencedor` registra um resultado (só o organizador).
- `/classificacao liga` mostra a classificação.
- `/rodada liga rodada` mostra as partidas jogadas (✅) e as que faltam (⏳).

## Testes

```bash
PYTHONPATH=src python -m pytest -q
```
