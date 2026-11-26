import sqlite3

import pytest

from liga.db import connect


@pytest.fixture
def conn():
    c = connect(":memory:")
    yield c
    c.close()


def test_tabelas_existem(conn):
    nomes = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert {"leagues", "participants", "matches"} <= nomes


def test_mesmo_nome_em_servidores_diferentes_nao_colide(conn):
    conn.execute(
        "INSERT INTO leagues (guild_id, name, organizer_id) VALUES (1, 'Liga Verão', 10)"
    )
    conn.execute(
        "INSERT INTO leagues (guild_id, name, organizer_id) VALUES (2, 'Liga Verão', 20)"
    )
    rows = conn.execute(
        "SELECT guild_id FROM leagues WHERE name = 'Liga Verão' ORDER BY guild_id"
    ).fetchall()
    assert [r[0] for r in rows] == [1, 2]


def test_mesmo_nome_no_mesmo_servidor_e_recusado(conn):
    conn.execute(
        "INSERT INTO leagues (guild_id, name, organizer_id) VALUES (1, 'Liga', 10)"
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO leagues (guild_id, name, organizer_id) VALUES (1, 'Liga', 11)"
        )
