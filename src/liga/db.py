import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS leagues (
    id INTEGER PRIMARY KEY,
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    organizer_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'ativa',
    UNIQUE (guild_id, name)
);

CREATE TABLE IF NOT EXISTS participants (
    id INTEGER PRIMARY KEY,
    league_id INTEGER NOT NULL REFERENCES leagues(id),
    member_id INTEGER NOT NULL,
    summoner_name TEXT NOT NULL,
    UNIQUE (league_id, member_id)
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY,
    league_id INTEGER NOT NULL REFERENCES leagues(id),
    round INTEGER NOT NULL,
    player_a_id INTEGER NOT NULL REFERENCES participants(id),
    player_b_id INTEGER NOT NULL REFERENCES participants(id),
    winner_id INTEGER NOT NULL REFERENCES participants(id)
);

CREATE TABLE IF NOT EXISTS fixtures (
    id INTEGER PRIMARY KEY,
    league_id INTEGER NOT NULL REFERENCES leagues(id),
    round INTEGER NOT NULL,
    player_a_id INTEGER NOT NULL REFERENCES participants(id),
    player_b_id INTEGER NOT NULL REFERENCES participants(id)
);
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn
