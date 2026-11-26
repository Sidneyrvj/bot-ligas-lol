import sqlite3

from liga.standings import StandingRow, compute_standings


class LigaError(Exception):
    """Erro de regra de negócio, com mensagem pronta para o usuário."""


def create_league(conn: sqlite3.Connection, guild_id: int, name: str, organizer_id: int) -> int:
    try:
        cur = conn.execute(
            "INSERT INTO leagues (guild_id, name, organizer_id) VALUES (?, ?, ?)",
            (guild_id, name, organizer_id),
        )
    except sqlite3.IntegrityError:
        raise LigaError(f"Já existe uma liga chamada '{name}' neste servidor.")
    conn.commit()
    return cur.lastrowid


def join_league(conn: sqlite3.Connection, league_id: int, member_id: int, summoner_name: str) -> int:
    nome = summoner_name.strip()
    ja_usado = conn.execute(
        "SELECT 1 FROM participants WHERE league_id = ? AND lower(summoner_name) = lower(?)",
        (league_id, nome),
    ).fetchone()
    if ja_usado:
        raise LigaError(f"O nome de invocador '{nome}' já está em uso nesta liga.")
    try:
        cur = conn.execute(
            "INSERT INTO participants (league_id, member_id, summoner_name) VALUES (?, ?, ?)",
            (league_id, member_id, nome),
        )
    except sqlite3.IntegrityError:
        raise LigaError("Você já está participando desta liga.")
    conn.commit()
    return cur.lastrowid


def add_guest(conn: sqlite3.Connection, league_id: int, actor_id: int, summoner_name: str) -> int:
    """Organizador adiciona jogador sem conta no servidor (member_id negativo e único)."""
    row = conn.execute("SELECT organizer_id FROM leagues WHERE id = ?", (league_id,)).fetchone()
    if row is None:
        raise LigaError("Liga não encontrada.")
    if actor_id != row[0]:
        raise LigaError("Só o organizador da liga pode adicionar jogadores.")
    (menor,) = conn.execute(
        "SELECT COALESCE(MIN(member_id), 0) FROM participants WHERE league_id = ?", (league_id,)
    ).fetchone()
    return join_league(conn, league_id, min(menor, 0) - 1, summoner_name)


def _participant_ids(conn: sqlite3.Connection, league_id: int) -> list[int]:
    return [r[0] for r in conn.execute(
        "SELECT id FROM participants WHERE league_id = ?", (league_id,)
    )]


def record_result(
    conn: sqlite3.Connection,
    league_id: int,
    actor_id: int,
    round: int,
    player_a_id: int,
    player_b_id: int,
    winner_id: int,
) -> None:
    (organizer_id,) = conn.execute(
        "SELECT organizer_id FROM leagues WHERE id = ?", (league_id,)
    ).fetchone()
    if actor_id != organizer_id:
        raise LigaError("Só o organizador da liga pode registrar resultados.")
    if player_a_id == player_b_id:
        raise LigaError("Um jogador não pode jogar contra si mesmo.")
    participantes = set(_participant_ids(conn, league_id))
    if player_a_id not in participantes or player_b_id not in participantes:
        raise LigaError("Um dos jogadores não participa desta liga.")
    if winner_id not in (player_a_id, player_b_id):
        raise LigaError("O vencedor precisa ser um dos dois jogadores da partida.")

    # Turno único: cada dupla joga uma vez na liga. Mesma rodada = correção do resultado.
    existente = conn.execute(
        """SELECT id, round FROM matches
           WHERE league_id = ?
             AND ((player_a_id = ? AND player_b_id = ?) OR (player_a_id = ? AND player_b_id = ?))""",
        (league_id, player_a_id, player_b_id, player_b_id, player_a_id),
    ).fetchone()
    if existente and existente[1] != round:
        raise LigaError(
            f"Esses jogadores já se enfrentaram na rodada {existente[1]} desta liga."
        )
    if existente:
        conn.execute("UPDATE matches SET winner_id = ? WHERE id = ?", (winner_id, existente[0]))
    else:
        conn.execute(
            "INSERT INTO matches (league_id, round, player_a_id, player_b_id, winner_id) VALUES (?, ?, ?, ?, ?)",
            (league_id, round, player_a_id, player_b_id, winner_id),
        )
    conn.commit()


def standings(conn: sqlite3.Connection, league_id: int) -> list[StandingRow]:
    matches = [
        (a, b, w)
        for a, b, w in conn.execute(
            "SELECT player_a_id, player_b_id, winner_id FROM matches WHERE league_id = ?",
            (league_id,),
        )
    ]
    return compute_standings(_participant_ids(conn, league_id), matches)


def _par(player_a_id: int, player_b_id: int) -> tuple:
    return (player_a_id, player_b_id, player_b_id, player_a_id)


def schedule_match(
    conn: sqlite3.Connection,
    league_id: int,
    actor_id: int,
    round: int,
    player_a_id: int,
    player_b_id: int,
) -> None:
    row = conn.execute("SELECT organizer_id FROM leagues WHERE id = ?", (league_id,)).fetchone()
    if row is None:
        raise LigaError("Liga não encontrada.")
    if actor_id != row[0]:
        raise LigaError("Só o organizador da liga pode agendar partidas.")
    if round < 1:
        raise LigaError("A rodada precisa ser 1 ou maior.")
    if player_a_id == player_b_id:
        raise LigaError("Um jogador não pode jogar contra si mesmo.")
    participantes = set(_participant_ids(conn, league_id))
    if player_a_id not in participantes or player_b_id not in participantes:
        raise LigaError("Um dos jogadores não participa desta liga.")
    cond = "((player_a_id = ? AND player_b_id = ?) OR (player_a_id = ? AND player_b_id = ?))"
    for tabela in ("fixtures", "matches"):
        ja = conn.execute(
            f"SELECT round FROM {tabela} WHERE league_id = ? AND {cond}",
            (league_id, *_par(player_a_id, player_b_id)),
        ).fetchone()
        if ja:
            raise LigaError(f"Essa dupla já está na rodada {ja[0]} desta liga.")
    conn.execute(
        "INSERT INTO fixtures (league_id, round, player_a_id, player_b_id) VALUES (?, ?, ?, ?)",
        (league_id, round, player_a_id, player_b_id),
    )
    conn.commit()


def pending_fixtures(conn: sqlite3.Connection, league_id: int, round: int) -> list[tuple[int, int]]:
    """Partidas agendadas na rodada que ainda não têm resultado."""
    rows = conn.execute(
        """SELECT f.player_a_id, f.player_b_id FROM fixtures f
           WHERE f.league_id = ? AND f.round = ?
             AND NOT EXISTS (
                 SELECT 1 FROM matches m
                 WHERE m.league_id = f.league_id
                   AND ((m.player_a_id = f.player_a_id AND m.player_b_id = f.player_b_id)
                     OR (m.player_a_id = f.player_b_id AND m.player_b_id = f.player_a_id)))
           ORDER BY f.id""",
        (league_id, round),
    ).fetchall()
    return [(a, b) for a, b in rows]
