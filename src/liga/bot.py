import sqlite3

import discord
from discord import app_commands

from liga.service import (
    LigaError,
    add_guest,
    create_league,
    join_league,
    pending_fixtures,
    record_result,
    schedule_match,
    standings,
)


def _liga_do_servidor(conn: sqlite3.Connection, guild_id: int, nome: str) -> int:
    row = conn.execute(
        "SELECT id FROM leagues WHERE guild_id = ? AND name = ?", (guild_id, nome)
    ).fetchone()
    if row is None:
        raise LigaError(f"Não encontrei a liga '{nome}' neste servidor.")
    return row[0]


def _participante(conn: sqlite3.Connection, league_id: int, nick: str) -> int:
    row = conn.execute(
        "SELECT id FROM participants WHERE league_id = ? AND summoner_name = ?",
        (league_id, nick),
    ).fetchone()
    if row is None:
        raise LigaError(f"'{nick}' não participa desta liga.")
    return row[0]


def build_bot(conn: sqlite3.Connection) -> discord.Client:
    client = discord.Client(intents=discord.Intents.default())
    tree = app_commands.CommandTree(client)
    client.tree = tree  # expõe a árvore de comandos para testes e para o on_ready

    async def responder(
        interaction: discord.Interaction, texto: str, publico: bool = False
    ) -> None:
        # Erros e avisos pessoais ficam privados; resultados e tabelas são públicos.
        await interaction.response.send_message(texto, ephemeral=not publico)

    @app_commands.guild_only()
    @tree.command(name="liga_criar", description="Cria uma liga neste servidor")
    @app_commands.describe(nome="Nome da liga")
    async def liga_criar(interaction: discord.Interaction, nome: str):
        try:
            create_league(conn, interaction.guild_id, nome, interaction.user.id)
            await responder(interaction, f"Liga '{nome}' criada. Você é o organizador.")
        except LigaError as e:
            await responder(interaction, str(e))

    @app_commands.guild_only()
    @tree.command(name="liga_entrar", description="Entra em uma liga com seu nome de invocador")
    @app_commands.describe(nome="Nome da liga", invocador="Seu nome de invocador")
    async def liga_entrar(interaction: discord.Interaction, nome: str, invocador: str):
        try:
            league_id = _liga_do_servidor(conn, interaction.guild_id, nome)
            join_league(conn, league_id, interaction.user.id, invocador)
            await responder(interaction, f"Você entrou na liga '{nome}' como {invocador}.")
        except LigaError as e:
            await responder(interaction, str(e))

    @app_commands.guild_only()
    @tree.command(name="liga_adicionar", description="Adiciona um jogador sem Discord à liga (só organizador)")
    @app_commands.describe(liga="Nome da liga", invocador="Nome de invocador do jogador")
    async def liga_adicionar(interaction: discord.Interaction, liga: str, invocador: str):
        try:
            league_id = _liga_do_servidor(conn, interaction.guild_id, liga)
            add_guest(conn, league_id, interaction.user.id, invocador)
            await responder(interaction, f"{invocador} foi adicionado à liga '{liga}'.")
        except LigaError as e:
            await responder(interaction, str(e))

    @app_commands.guild_only()
    @tree.command(name="agendar", description="Agenda uma partida na rodada (só organizador)")
    @app_commands.describe(
        liga="Nome da liga", rodada="Número da rodada",
        jogador_a="Invocador do primeiro jogador", jogador_b="Invocador do segundo jogador",
    )
    async def agendar(interaction: discord.Interaction, liga: str, rodada: int,
                      jogador_a: str, jogador_b: str):
        try:
            league_id = _liga_do_servidor(conn, interaction.guild_id, liga)
            a = _participante(conn, league_id, jogador_a)
            b = _participante(conn, league_id, jogador_b)
            schedule_match(conn, league_id, interaction.user.id, rodada, a, b)
            await responder(
                interaction,
                f"Partida agendada na rodada {rodada}: {jogador_a} x {jogador_b}.",
                publico=True,
            )
        except LigaError as e:
            await responder(interaction, str(e))

    @app_commands.guild_only()
    @tree.command(name="resultado", description="Registra o resultado de uma partida (só organizador)")
    @app_commands.describe(
        liga="Nome da liga", rodada="Número da rodada",
        jogador_a="Invocador do primeiro jogador", jogador_b="Invocador do segundo jogador",
        vencedor="Invocador que venceu",
    )
    async def resultado(interaction: discord.Interaction, liga: str, rodada: int,
                        jogador_a: str, jogador_b: str, vencedor: str):
        try:
            league_id = _liga_do_servidor(conn, interaction.guild_id, liga)
            a = _participante(conn, league_id, jogador_a)
            b = _participante(conn, league_id, jogador_b)
            w = _participante(conn, league_id, vencedor)
            record_result(conn, league_id, interaction.user.id, rodada, a, b, w)
            await responder(interaction, f"Resultado registrado: {vencedor} venceu na rodada {rodada}.", publico=True)
        except LigaError as e:
            await responder(interaction, str(e))

    @app_commands.guild_only()
    @tree.command(name="classificacao", description="Mostra a classificação da liga")
    @app_commands.describe(liga="Nome da liga")
    async def classificacao(interaction: discord.Interaction, liga: str):
        try:
            league_id = _liga_do_servidor(conn, interaction.guild_id, liga)
            nomes = dict(conn.execute(
                "SELECT id, summoner_name FROM participants WHERE league_id = ?", (league_id,)
            ).fetchall())
            linhas = [f"**Classificação — {liga}**"]
            for pos, row in enumerate(standings(conn, league_id), start=1):
                linhas.append(
                    f"{pos}. {nomes[row.participant_id]} — {row.points} pts "
                    f"({row.wins}V/{row.losses}D)"
                )
            await responder(interaction, "\n".join(linhas), publico=True)
        except LigaError as e:
            await responder(interaction, str(e))

    @app_commands.guild_only()
    @tree.command(name="rodada", description="Lista as partidas de uma rodada")
    @app_commands.describe(liga="Nome da liga", rodada="Número da rodada")
    async def rodada(interaction: discord.Interaction, liga: str, rodada: int):
        try:
            league_id = _liga_do_servidor(conn, interaction.guild_id, liga)
            nomes = dict(conn.execute(
                "SELECT id, summoner_name FROM participants WHERE league_id = ?", (league_id,)
            ).fetchall())
            jogadas = conn.execute(
                "SELECT player_a_id, player_b_id, winner_id FROM matches WHERE league_id = ? AND round = ?",
                (league_id, rodada),
            ).fetchall()
            faltam = pending_fixtures(conn, league_id, rodada)
            if not jogadas and not faltam:
                await responder(interaction, f"Nenhuma partida na rodada {rodada}.")
                return
            linhas = [f"**Rodada {rodada} — {liga}**"]
            for a, b, w in jogadas:
                linhas.append(f"✅ {nomes[a]} x {nomes[b]} — vencedor: {nomes[w]}")
            for a, b in faltam:
                linhas.append(f"⏳ {nomes[a]} x {nomes[b]} — a jogar")
            await responder(interaction, "\n".join(linhas), publico=True)
        except LigaError as e:
            await responder(interaction, str(e))

    @client.event
    async def on_ready():
        await tree.sync()

    return client
