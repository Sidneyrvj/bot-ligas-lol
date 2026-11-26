import pytest

from liga.db import connect
from liga.service import (
    LigaError,
    create_league,
    join_league,
    record_result,
    standings,
)

ORGANIZADOR = 100


@pytest.fixture
def conn():
    c = connect(":memory:")
    yield c
    c.close()


@pytest.fixture
def liga(conn):
    league_id = create_league(conn, guild_id=1, name="Liga", organizer_id=ORGANIZADOR)
    a = join_league(conn, league_id, member_id=10, summoner_name="Faker1")
    b = join_league(conn, league_id, member_id=11, summoner_name="Faker2")
    return league_id, a, b


def test_participante_fora_da_liga_e_recusado(conn, liga):
    league_id, a, _ = liga
    with pytest.raises(LigaError):
        record_result(conn, league_id, ORGANIZADOR, 1, a, 999, a)


def test_mesma_partida_duas_vezes_nao_duplica_pontos(conn, liga):
    league_id, a, b = liga
    record_result(conn, league_id, ORGANIZADOR, 1, a, b, a)
    record_result(conn, league_id, ORGANIZADOR, 1, a, b, a)
    rows = {r.participant_id: r for r in standings(conn, league_id)}
    assert rows[a].points == 3
    assert rows[b].points == 0


def test_correcao_substitui_o_vencedor(conn, liga):
    league_id, a, b = liga
    record_result(conn, league_id, ORGANIZADOR, 1, a, b, a)
    record_result(conn, league_id, ORGANIZADOR, 1, a, b, b)
    rows = {r.participant_id: r for r in standings(conn, league_id)}
    assert rows[a].points == 0
    assert rows[b].points == 3


def test_jogador_contra_si_mesmo_e_recusado(conn, liga):
    league_id, a, _ = liga
    with pytest.raises(LigaError):
        record_result(conn, league_id, ORGANIZADOR, 1, a, a, a)


def test_nao_organizador_nao_registra(conn, liga):
    league_id, a, b = liga
    with pytest.raises(LigaError):
        record_result(conn, league_id, 555, 1, a, b, a)


def test_nome_de_liga_duplicado_no_mesmo_servidor_e_recusado(conn):
    create_league(conn, guild_id=1, name="Liga", organizer_id=ORGANIZADOR)
    with pytest.raises(LigaError):
        create_league(conn, guild_id=1, name="Liga", organizer_id=ORGANIZADOR)


def test_mesmo_nome_em_outro_servidor_e_permitido(conn):
    create_league(conn, guild_id=1, name="Liga", organizer_id=ORGANIZADOR)
    create_league(conn, guild_id=2, name="Liga", organizer_id=ORGANIZADOR)


def test_mesmo_nome_de_invocador_na_liga_e_recusado(conn, liga):
    league_id, _, _ = liga
    with pytest.raises(LigaError):
        join_league(conn, league_id, member_id=99, summoner_name="Faker1")


def test_nome_de_invocador_ignora_caixa_e_espacos(conn, liga):
    league_id, _, _ = liga
    with pytest.raises(LigaError):
        join_league(conn, league_id, member_id=99, summoner_name="  faker1 ")


def test_mesma_dupla_em_outra_rodada_e_recusada(conn, liga):
    league_id, a, b = liga
    record_result(conn, league_id, ORGANIZADOR, 1, a, b, a)
    with pytest.raises(LigaError):
        record_result(conn, league_id, ORGANIZADOR, 2, a, b, b)
    rows = {r.participant_id: r for r in standings(conn, league_id)}
    assert rows[a].points == 3 and rows[b].points == 0


def test_organizador_adiciona_convidado_sem_discord(conn, liga):
    from liga.service import add_guest

    league_id, a, b = liga
    guest = add_guest(conn, league_id, ORGANIZADOR, "Convidado")
    record_result(conn, league_id, ORGANIZADOR, 1, a, guest, guest)
    rows = {r.participant_id: r for r in standings(conn, league_id)}
    assert rows[guest].points == 3


def test_dois_convidados_na_mesma_liga(conn, liga):
    from liga.service import add_guest

    league_id, _, _ = liga
    g1 = add_guest(conn, league_id, ORGANIZADOR, "Conv1")
    g2 = add_guest(conn, league_id, ORGANIZADOR, "Conv2")
    assert g1 != g2


def test_nao_organizador_nao_adiciona_convidado(conn, liga):
    from liga.service import add_guest

    league_id, _, _ = liga
    with pytest.raises(LigaError):
        add_guest(conn, league_id, 555, "Convidado")


def test_agendar_e_listar_pendentes(conn, liga):
    from liga.service import pending_fixtures, schedule_match

    league_id, a, b = liga
    schedule_match(conn, league_id, ORGANIZADOR, 1, a, b)
    assert pending_fixtures(conn, league_id, 1) == [(a, b)]


def test_partida_jogada_sai_das_pendentes(conn, liga):
    from liga.service import pending_fixtures, schedule_match

    league_id, a, b = liga
    schedule_match(conn, league_id, ORGANIZADOR, 1, a, b)
    record_result(conn, league_id, ORGANIZADOR, 1, b, a, a)
    assert pending_fixtures(conn, league_id, 1) == []


def test_nao_organizador_nao_agenda(conn, liga):
    from liga.service import schedule_match

    league_id, a, b = liga
    with pytest.raises(LigaError):
        schedule_match(conn, league_id, 555, 1, a, b)


def test_agendar_contra_si_mesmo_ou_fora_da_liga_e_recusado(conn, liga):
    from liga.service import schedule_match

    league_id, a, _ = liga
    with pytest.raises(LigaError):
        schedule_match(conn, league_id, ORGANIZADOR, 1, a, a)
    with pytest.raises(LigaError):
        schedule_match(conn, league_id, ORGANIZADOR, 1, a, 999)


def test_mesma_dupla_agendada_duas_vezes_e_recusada(conn, liga):
    from liga.service import schedule_match

    league_id, a, b = liga
    schedule_match(conn, league_id, ORGANIZADOR, 1, a, b)
    with pytest.raises(LigaError):
        schedule_match(conn, league_id, ORGANIZADOR, 2, b, a)


def test_dupla_que_ja_jogou_nao_pode_ser_agendada_de_novo(conn, liga):
    from liga.service import schedule_match

    league_id, a, b = liga
    record_result(conn, league_id, ORGANIZADOR, 1, a, b, a)
    with pytest.raises(LigaError):
        schedule_match(conn, league_id, ORGANIZADOR, 2, a, b)
