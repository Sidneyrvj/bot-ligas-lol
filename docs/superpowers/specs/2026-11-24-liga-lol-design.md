# Bot de Discord para ligas de League of Legends: design

Data: 2026-11-24
Status: aguardando aprovação

## Intenção e motivo

Criar um bot para servidores de Discord que organiza ligas de League of Legends em formato de pontos corridos, com classificação atualizada. O objetivo é atender pequenas comunidades e grupos de amigos que hoje organizam campeonatos em planilhas ou mensagens soltas. O projeto também serve como primeiro projeto do autor, como portfólio para futuros clientes de bots de nicho.

## Objetivos

- Permitir que um organizador crie uma liga em um servidor, cadastre participantes e registre resultados de partidas.
- Gerar automaticamente a classificação, com pontos, vitórias e desempate.
- Mostrar a rodada atual e as partidas que faltam.
- Manter ligas de servidores diferentes completamente separadas.

## Não objetivos (nesta versão)

- Integração com a API da Riot para importar partidas automaticamente.
- Mata-mata, fase de grupos ou outros formatos além de pontos corridos.
- Consulta de perfil, histórico ou estatísticas de jogadores.
- Hospedagem em nuvem. O bot roda na máquina do autor.
- Suporte a outros jogos, como Roblox, que fica para a segunda fase.

## Antiobjetivos

- O bot não deve permitir que qualquer membro registre um resultado, porque isso abriria espaço para disputas e fraudes.
- O bot não deve misturar dados entre servidores.

## Restrições

- Linguagem: Python, com discord.py.
- Banco de dados: SQLite, em um arquivo local.
- Quem desenvolve é iniciante em programação, então o código precisa ser simples e bem organizado.
- O LoL não tem empates, então a pontuação não precisa de caso de empate.
- Nomes de invocador são informados manualmente pelos participantes.

## Abordagens consideradas

1. **Resultados manuais (escolhida).** O organizador registra cada partida com um comando. É simples de construir e de testar, e não depende de cadastro na API da Riot.
2. **Resultados automáticos pela API da Riot.** Mais impressionante e menos trabalhosa para o organizador, mas exige cadastro, lidar com limites de requisições e associar contas aos nomes de invocador. Fica como melhoria futura.
3. **Formato mata-mata ou fase de grupos.** Descartados nesta versão, porque exigem lógica de chaveamento mais complexa. Podem ser acrescentados depois.

## Decisões de desenho

**Pontuação e critérios**
- Vitória: 3 pontos. Derrota: 0 pontos.
- Desempate, nesta ordem: número de vitórias, depois resultado do confronto direto.

**Permissões**
- Quem cria a liga vira o organizador da liga.
- Só o organizador pode registrar ou corrigir resultados.

**Comandos**
- Criar uma liga.
- Entrar em uma liga com o nome de invocador.
- Registrar o resultado de uma partida.
- Ver a classificação.
- Listar as partidas da rodada atual.

**Dados**
- Liga: id, servidor, nome, organizador, status.
- Participante: liga, membro do Discord, nome de invocador.
- Partida: liga, rodada, participante A, participante B, vencedor.
- Cada tabela referencia a liga, para isolar os dados entre servidores.

## Decisões minhas (podem ser revistas)

- A pontuação e o desempate foram definidos por mim, com base no formato de pontos corridos sem empate.
- Não haverá limite fixo de participantes por liga nesta versão.
- O bot rodará localmente, sem hospedagem, até haver clientes.

## O que fica para o construtor

- Como montar a tabela de partidas da rodada, incluindo o agendamento automático ou manual das rodadas.
- Estrutura de pastas do projeto e organização dos arquivos.
- Como tratar correções de resultado já registrado, mantendo a classificação consistente.
- Como testar os comandos sem depender de um servidor real de Discord.
