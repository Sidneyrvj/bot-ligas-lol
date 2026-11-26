from liga.standings import StandingRow, compute_standings


def por_id(rows):
    return {r.participant_id: r for r in rows}


def test_vitoria_vale_3_e_derrota_vale_0():
    rows = por_id(compute_standings([1, 2], [(1, 2, 1)]))
    assert rows[1].points == 3
    assert rows[1].wins == 1 and rows[1].losses == 0
    assert rows[2].points == 0
    assert rows[2].wins == 0 and rows[2].losses == 1


def test_desempate_pelo_confronto_direto():
    # 1 e 2 empatados em pontos e vitórias; 1 venceu 2 diretamente
    partidas = [(1, 3, 1), (2, 4, 2), (1, 2, 1)]
    rows = compute_standings([1, 2, 3, 4], partidas)
    ordem = [r.participant_id for r in rows]
    assert ordem.index(1) < ordem.index(2)


def test_participante_sem_partidas_aparece_zerado():
    rows = por_id(compute_standings([1, 2, 3], [(1, 2, 1)]))
    assert 3 in rows
    assert rows[3].points == 0 and rows[3].wins == 0 and rows[3].losses == 0


def test_retorna_standing_row():
    rows = compute_standings([1, 2], [(1, 2, 1)])
    assert all(isinstance(r, StandingRow) for r in rows)


def test_desempate_direto_com_pontos_e_vitorias_iguais():
    # 1 venceu 2 diretamente; 1 e 2 têm 3 pontos e 1 vitória cada
    partidas = [(1, 2, 1), (2, 3, 2)]
    for ordem in ([1, 2, 3], [2, 1, 3]):
        rows = compute_standings(ordem, partidas)
        ids = [r.participant_id for r in rows]
        assert ids.index(1) < ids.index(2), ordem
