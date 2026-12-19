from copy import deepcopy
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from pcpe_tendencias_v1 import dados, backtest, pesos, historico_habilitado

ROOT = Path(__file__).resolve().parents[1]

def test_18_itens_classificados_e_backtest_falhou_contra_neutro():
    d = dados()
    assert sum(len(x["itens"]) for x in d["provas"]) == 18
    assert len(d["temas"]) == 11
    r, = backtest(d)
    assert (r["N_treino"], r["N_teste"]) == (8,7)
    assert len(r["temas_nos_dois"]) == 5
    assert r["uniforme"]["log"] == pytest.approx(2.39789527)
    assert r["frequencia"]["log"] == pytest.approx(2.44933385)
    assert r["frequencia"]["brier"] > r["uniforme"]["brier"]
    assert not historico_habilitado(d,[r])

def test_nao_usa_resultados_futuros_duplicatas_nem_peso_zero():
    d = dados()
    mut = deepcopy(d)
    mut["provas"][0]["resultado_final_data"] = "2024-03-01"
    assert backtest(mut) == []
    mut["provas"].append(mut["provas"][0])
    with pytest.raises(ValueError):
        backtest(mut)
    p = pesos(d["temas"], {"fundamentos":3})
    assert sum(p.values()) == pytest.approx(1)
    assert min(p.values()) > 0

def test_menu_tem_padroes_ligados_ao_aplicativo():
    t = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not t.exception
    assert any("Padrões da banca" in c.label for c in t.expander)
    assert any("Amostra insuficiente" in x.value for x in t.info)

    next(b for b in t.button if b.label == "Treinar Balanço Patrimonial em 3 formatos").click().run()
    assert not t.exception
    assert [q["id"] for q in t.session_state.focus_rodada["questoes"]] == ["BPX06", "BPX01", "BPX03"]
