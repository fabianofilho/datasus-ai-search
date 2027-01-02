"""
Testes das funções puras que leem a pergunta do usuário em backend/main.py:
detect_datasets_from_question (quais datasets a pergunta pede, para baixar e
consultar) e detect_years_from_question (quais anos). Sem rede e sem banco.

Os testes chamados test_comportamento_atual descrevem o que o código faz
hoje, não o que deveria fazer. Se um deles falhar, a detecção mudou: reveja
o caso e atualize o teste junto.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from backend import main


# detect_datasets_from_question

@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("Quantos óbitos em SP em 2019?", ["sim_do"]),
        ("Quantas internações em SP em 2019?", ["sih_rd"]),
        ("Quantos procedimentos ambulatoriais em SP em 2019?", ["sia_pa"]),
        ("Qual a população de SP em 2019?", ["ibge_pop"]),
    ],
    ids=["sim_do", "sih_rd", "sia_pa", "ibge_pop"],
)
def test_pergunta_com_um_dataset_devolve_so_esse(pergunta, esperado):
    assert main.detect_datasets_from_question(pergunta) == esperado


# Em cada pergunta os datasets aparecem na ordem inversa à do dicionário
# DATASET_KEYWORDS (sim_do, sih_rd, sia_pa, ibge_pop): o resultado segue o
# dicionário, não a ordem do texto.
@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("Quantas internações e quantos óbitos em SP em 2019?", ["sim_do", "sih_rd"]),
        ("Comparar procedimentos ambulatoriais e internações em SP em 2019", ["sih_rd", "sia_pa"]),
        ("Qual a população e o número de óbitos em SP em 2019?", ["sim_do", "ibge_pop"]),
        ("Comparar população e procedimentos ambulatoriais em SP em 2019", ["sia_pa", "ibge_pop"]),
        ("Comparar população, internações e óbitos em SP em 2019", ["sim_do", "sih_rd", "ibge_pop"]),
    ],
    ids=[
        "obitos_depois_de_internacoes",
        "internacoes_depois_de_ambulatorial",
        "obitos_depois_de_populacao",
        "populacao_depois_de_ambulatorial",
        "tres_datasets_invertidos",
    ],
)
def test_datasets_seguem_a_ordem_do_dicionario(pergunta, esperado):
    assert main.detect_datasets_from_question(pergunta) == esperado


@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("quantos óbitos em sp em 2019?", ["sim_do"]),
        ("quantas internações em sp em 2019?", ["sih_rd"]),
        ("quantos procedimentos ambulatoriais em sp em 2019?", ["sia_pa"]),
        ("qual a população de sp em 2019?", ["ibge_pop"]),
        # Com dois datasets: "óbito" em maiúsculo tem de ser detectado de
        # verdade, porque não detectar nada também devolve ["sim_do"].
        ("quantos óbitos e internações em sp em 2019?", ["sim_do", "sih_rd"]),
    ],
    ids=["sim_do", "sih_rd", "sia_pa", "ibge_pop", "sim_do_e_sih_rd"],
)
def test_maiusculas_e_minusculas_dao_o_mesmo_resultado(pergunta, esperado):
    # As variações de caixa incluem letra acentuada em maiúsculo (Óbitos,
    # INTERNAÇÕES, POPULAÇÃO) e caixa alternada.
    assert main.detect_datasets_from_question(pergunta) == esperado
    alternada = "".join(c.upper() if i % 2 else c for i, c in enumerate(pergunta))
    for variante in (pergunta.upper(), pergunta.title(), pergunta.capitalize(), alternada):
        assert main.detect_datasets_from_question(variante) == esperado, variante


@pytest.mark.parametrize(
    "pergunta",
    ["Quantos casos em SP em 2019?", "Qual o total em SP em 2019?", "Em SP, 2019", "", "   "],
    ids=["casos", "total", "so_uf_e_ano", "vazia", "so_espacos"],
)
def test_pergunta_sem_palavra_chave_devolve_sim_do(pergunta):
    assert main.detect_datasets_from_question(pergunta) == ["sim_do"]


# A função só põe a pergunta em minúsculas e não tira o acento, por isso o
# dicionário repete a palavra-chave sem acento (obito, internac, populac,
# atencao basica).
@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("Quantos obitos em SP em 2019?", ["sim_do"]),
        ("Quantas internacoes em SP em 2019?", ["sih_rd"]),
        ("Qual a populacao de SP em 2019?", ["ibge_pop"]),
        ("Cobertura da atencao basica em SP em 2019?", ["sia_pa"]),
    ],
    ids=["sim_do", "sih_rd", "ibge_pop", "sia_pa"],
)
def test_pergunta_sem_acento_tambem_detecta(pergunta, esperado):
    assert main.detect_datasets_from_question(pergunta) == esperado


# Comportamento atual: a detecção é "palavra-chave contida na pergunta", sem
# limite de palavra. Palavra comum que contém a palavra-chave acende um
# dataset que a pergunta não pediu.
@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        # Comportamento atual: "sim" casa dentro de "assim" e acende sim_do.
        ("Assim, quantas internações ocorreram em SP em 2019?", ["sim_do", "sih_rd"]),
        # Comportamento atual: "alta" casa dentro de "faltam" e acende sih_rd.
        ("Por que faltam dados de população de 2019?", ["sih_rd", "ibge_pop"]),
        # Comportamento atual: "sia" casa dentro de "anestesia" e acende sia_pa.
        ("Óbitos por complicações da anestesia em SP em 2019", ["sim_do", "sia_pa"]),
        # Comportamento atual: "consulta" casa no início de "consultar" e acende sia_pa.
        ("Como consultar os dados de internações em 2019?", ["sih_rd", "sia_pa"]),
    ],
    ids=["assim", "faltam", "anestesia", "consultar"],
)
def test_comportamento_atual_palavra_chave_casa_dentro_de_outra_palavra(pergunta, esperado):
    assert main.detect_datasets_from_question(pergunta) == esperado


@pytest.mark.parametrize(
    "pergunta",
    [
        # Comportamento atual: "internados" não contém "internaç" nem "internac".
        "Quantos pacientes internados em SP em 2019?",
        # Comportamento atual: "hospitais" não contém "hospital".
        "Quantos hospitais em SP em 2019?",
    ],
    ids=["internados", "hospitais"],
)
def test_comportamento_atual_palavra_sem_a_forma_exata_cai_no_padrao_sim_do(pergunta):
    assert main.detect_datasets_from_question(pergunta) == ["sim_do"]


# detect_years_from_question

@pytest.mark.parametrize(
    "pergunta, esperado",
    [("Quantos óbitos em SP em 2019?", [2019]), ("Internações em SP em 1996", [1996])],
    ids=["2019", "1996"],
)
def test_pergunta_com_um_ano(pergunta, esperado):
    assert main.detect_years_from_question(pergunta) == esperado


def test_pergunta_com_dois_anos():
    assert main.detect_years_from_question("Quantos óbitos em SP em 2019 e 2020?") == [2019, 2020]


@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("Quantos óbitos em SP em 2019, 2020.", [2019, 2020]),
        ("Óbitos em 2019, 2020 e 2021?", [2019, 2020, 2021]),
        ("Óbitos em 2019/2020?", [2019, 2020]),
        ("Óbitos em 2019-2020", [2019, 2020]),
    ],
    ids=["virgula_e_ponto_final", "tres_anos", "barra", "hifen"],
)
def test_anos_em_texto_com_pontuacao(pergunta, esperado):
    assert main.detect_years_from_question(pergunta) == esperado


@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("Óbitos em 1980", [1980]),
        ("Óbitos em 1999", [1999]),
        ("Óbitos em 2000", [2000]),
        ("Óbitos em 2029", [2029]),
        ("Óbitos em 1979", ["*"]),
        ("Óbitos em 2030", ["*"]),
        ("Óbitos em 1979 e 2030", ["*"]),
        ("Óbitos em 1980 e 2029", [1980, 2029]),
    ],
    ids=["1980", "1999", "2000", "2029", "1979", "2030", "1979_e_2030", "1980_e_2029"],
)
def test_limites_dos_anos(pergunta, esperado):
    # Entram de 1980 a 2029 (19[89]\d ou 20[012]\d); 1979 e 2030 ficam de fora.
    assert main.detect_years_from_question(pergunta) == esperado


@pytest.mark.parametrize(
    "pergunta",
    ["Óbitos em 12019", "Óbitos em 20199", "Óbitos em 11989", "Óbitos em 19980"],
    ids=["12019", "20199", "11989", "19980"],
)
def test_numero_colado_em_outro_nao_e_ano(pergunta):
    # Um dígito colado antes ou depois, em cada uma das duas faixas (19xx e 20xx).
    assert main.detect_years_from_question(pergunta) == ["*"]


@pytest.mark.parametrize(
    "pergunta",
    ["Quantos óbitos em SP?", "Óbitos em SP e RJ", "", "   "],
    ids=["so_pergunta", "so_ufs", "vazia", "so_espacos"],
)
def test_pergunta_sem_ano_devolve_coringa(pergunta):
    assert main.detect_years_from_question(pergunta) == ["*"]


def test_anos_devolvidos_sao_inteiros():
    resultado = main.detect_years_from_question("Quantos óbitos em SP em 2019 e 2020?")
    assert resultado == [2019, 2020]
    assert [type(ano) for ano in resultado] == [int, int]


def test_comportamento_atual_quantidade_que_parece_ano_e_lida_como_ano():
    # Comportamento atual: 2000 é quantidade de habitantes, mas volta como ano a baixar.
    pergunta = "Quantos municípios com até 2000 habitantes em 2010?"
    assert main.detect_years_from_question(pergunta) == [2000, 2010]


def test_comportamento_atual_faixa_de_anos_nao_e_expandida():
    # Comportamento atual: só os extremos voltam; 2019, 2020 e 2021 ficam de fora.
    assert main.detect_years_from_question("Óbitos em SP entre 2018 e 2022") == [2018, 2022]


def test_comportamento_atual_ano_repetido_entra_duas_vezes():
    # Comportamento atual: o mesmo ano citado duas vezes volta duas vezes, sem deduplicar.
    assert main.detect_years_from_question("Óbitos em SP em 2019 e em RJ em 2019") == [2019, 2019]
