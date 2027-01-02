"""
Testes do DataManager (src/data_manager.py): pasta do banco, conexão única,
consulta, texto do esquema, context manager e a inicialização com o módulo
datasus_db trocado por um falso. Sem rede: os bancos são de brinquedo, criados
aqui mesmo sobre tmp_path. Descreve o que o código faz hoje.
"""

import sys
import logging
from pathlib import Path
from types import ModuleType

import duckdb
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from data_manager import DataManager


CABECALHO_ESQUEMA = "# Esquema do Banco de Dados DATASUS\n\n"
CABECALHO_TABELA_MD = "| Coluna | Tipo | Descrição |\n|--------|------|-------------|\n"
DATASETS_PADRAO = ["sim_do", "sih_rd", "sia_pa", "ibge_pop"]
# dataset pedido ao initialize_database -> função chamada no módulo datasus_db
FUNCOES_DO_DATASUS_DB = {
    "sim_do": "import_sim_do",
    "sih_rd": "import_sih_rd",
    "sia_pa": "import_sia_pa",
    "ibge_pop": "import_ibge_pop",
    "auxiliar": "import_auxiliar_tables",
}


@pytest.fixture
def caminho_banco(tmp_path):
    return str(tmp_path / "datasus.db")


@pytest.fixture
def dm(caminho_banco):
    """DataManager sobre um banco novo em tmp_path, sempre fechado ao fim do teste."""
    gerenciador = DataManager(caminho_banco)
    yield gerenciador
    gerenciador.close()


@pytest.fixture
def instalar_datasus_db_falso(monkeypatch):
    """Põe em sys.modules um módulo falso no lugar do datasus_db.

    Cada importação só registra (nome do dataset, db_file) numa lista devolvida
    ao teste. Com falha_em, a importação desse dataset registra e levanta
    RuntimeError depois.
    """

    def _instalar(falha_em=None):
        chamadas = []

        def _importacao(dataset):
            def funcao(db_file):
                chamadas.append((dataset, db_file))
                if dataset == falha_em:
                    raise RuntimeError(f"falha simulada em {dataset}")

            return funcao

        modulo = ModuleType("datasus_db")
        for dataset, funcao in FUNCOES_DO_DATASUS_DB.items():
            setattr(modulo, funcao, _importacao(dataset))
        monkeypatch.setitem(sys.modules, "datasus_db", modulo)
        return chamadas

    return _instalar


# 1. __init__


def test_init_cria_a_pasta_pai_e_nao_abre_conexao(tmp_path):
    caminho = tmp_path / "novo" / "aninhado" / "datasus.db"
    assert not caminho.parent.exists()

    dm = DataManager(str(caminho))

    assert dm.db_path == str(caminho)
    assert caminho.parent.is_dir()
    assert dm.conn is None
    assert not caminho.exists()  # o arquivo do banco só nasce no connect()


def test_init_com_pasta_ja_existente_nao_falha(caminho_banco):
    DataManager(caminho_banco)
    segundo = DataManager(caminho_banco)
    assert segundo.conn is None


# 2. connect e close


def test_connect_abre_uma_vez_e_devolve_sempre_a_mesma_conexao(dm):
    assert dm.conn is None

    primeira = dm.connect()

    assert isinstance(primeira, duckdb.DuckDBPyConnection)
    assert primeira is dm.conn
    assert dm.connect() is primeira
    assert dm.connect() is primeira
    assert primeira.execute("SELECT 1").fetchall() == [(1,)]


def test_close_fecha_a_conexao_e_volta_conn_a_none(dm):
    conexao = dm.connect()

    dm.close()

    assert dm.conn is None
    with pytest.raises(duckdb.Error):
        conexao.execute("SELECT 1")  # a conexão antiga foi fechada de verdade
    assert dm.connect() is not conexao  # depois do close, abre uma conexão nova


def test_close_duas_vezes_nao_da_erro(dm):
    dm.connect()
    dm.close()
    dm.close()
    assert dm.conn is None


def test_close_sem_conexao_aberta_nao_da_erro(dm):
    dm.close()
    assert dm.conn is None


# 3. execute_query


def test_execute_query_devolve_as_linhas_da_tabela(dm):
    conn = dm.connect()
    conn.execute("CREATE TABLE municipios (id INTEGER, nome VARCHAR)")
    conn.execute("INSERT INTO municipios VALUES (1, 'Alpha'), (2, 'Beta'), (3, 'Gamma')")

    linhas = dm.execute_query("SELECT nome FROM municipios WHERE id > 1 ORDER BY id")

    assert linhas == [("Beta",), ("Gamma",)]


def test_execute_query_abre_a_conexao_se_necessario(dm):
    assert dm.conn is None
    assert dm.execute_query("SELECT 40 + 2") == [(42,)]
    assert dm.conn is not None


@pytest.mark.parametrize(
    "sql",
    [
        "SELEC 1",  # erro de sintaxe
        "SELECT * FROM tabela_que_nao_existe",  # tabela ausente
    ],
)
def test_execute_query_propaga_o_erro_de_sql(dm, sql):
    dm.connect()

    with pytest.raises(duckdb.Error):
        dm.execute_query(sql)

    # depois do erro a conexão continua aberta e usável
    assert dm.conn is not None
    assert dm.execute_query("SELECT 1") == [(1,)]


# 4. get_schema_info


def test_get_schema_info_sem_tabelas_devolve_so_o_cabecalho(dm):
    assert dm.get_schema_info() == CABECALHO_ESQUEMA


def test_get_schema_info_com_duas_tabelas_lista_cada_coluna(dm):
    conn = dm.connect()
    conn.execute("CREATE TABLE municipios (id INTEGER, nome VARCHAR, uf VARCHAR)")
    conn.execute("CREATE TABLE procedimentos (codigo BIGINT, descricao VARCHAR)")

    texto = dm.get_schema_info()

    # cabeçalho geral e um bloco por tabela, sem depender da ordem das tabelas
    partes = texto.split("## Tabela: ")
    assert partes[0] == CABECALHO_ESQUEMA
    secoes = {}
    for bloco in partes[1:]:
        nome, _, corpo = bloco.partition("\n")
        secoes[nome] = corpo
    assert set(secoes) == {"municipios", "procedimentos"}

    assert secoes["municipios"] == (
        CABECALHO_TABELA_MD
        + "| id | INTEGER | - |\n"
        + "| nome | VARCHAR | - |\n"
        + "| uf | VARCHAR | - |\n"
        + "\n"
    )
    assert secoes["procedimentos"] == (
        CABECALHO_TABELA_MD
        + "| codigo | BIGINT | - |\n"
        + "| descricao | VARCHAR | - |\n"
        + "\n"
    )
    linhas_de_coluna = [linha for linha in texto.splitlines() if linha.endswith("| - |")]
    assert len(linhas_de_coluna) == 5


def test_get_schema_info_propaga_o_erro_e_loga(dm, monkeypatch, caplog):
    class ConexaoQuebrada:
        """Conexão cuja primeira consulta já falha, como num banco corrompido."""

        def execute(self, sql):
            raise duckdb.Error("falha simulada ao ler o esquema")

    monkeypatch.setattr(dm, "connect", lambda: ConexaoQuebrada())

    with caplog.at_level(logging.ERROR, logger="data_manager"):
        with pytest.raises(duckdb.Error, match="falha simulada ao ler o esquema"):
            dm.get_schema_info()

    assert "Erro ao obter informações do esquema: falha simulada ao ler o esquema" in caplog.text


# 5. context manager


def test_context_manager_abre_no_with_e_fecha_ao_sair(caminho_banco):
    dm = DataManager(caminho_banco)
    assert dm.conn is None

    with dm as entrada:
        assert entrada is dm
        assert isinstance(dm.conn, duckdb.DuckDBPyConnection)
        assert dm.execute_query("SELECT 7") == [(7,)]

    assert dm.conn is None


def test_context_manager_fecha_quando_o_bloco_levanta_excecao(caminho_banco):
    dm = DataManager(caminho_banco)

    with pytest.raises(ValueError, match="falha de proposito no bloco"):
        with dm:
            dm.execute_query("CREATE TABLE t AS SELECT 1 AS x")
            raise ValueError("falha de proposito no bloco")

    assert dm.conn is None


# 6. initialize_database com o datasus_db falso


def test_initialize_sem_argumento_chama_os_quatro_da_lista_padrao_na_ordem(dm, instalar_datasus_db_falso):
    chamadas = instalar_datasus_db_falso()

    dm.initialize_database()

    assert chamadas == [(nome, dm.db_path) for nome in DATASETS_PADRAO]


def test_initialize_com_lista_chama_so_o_pedido(dm, instalar_datasus_db_falso):
    chamadas = instalar_datasus_db_falso()

    dm.initialize_database(["sia_pa"])

    assert chamadas == [("sia_pa", dm.db_path)]


def test_initialize_auxiliar_chama_import_auxiliar_tables(dm, instalar_datasus_db_falso):
    chamadas = instalar_datasus_db_falso()

    dm.initialize_database(["auxiliar"])

    assert chamadas == [("auxiliar", dm.db_path)]


def test_initialize_nome_desconhecido_e_ignorado_sem_erro(dm, instalar_datasus_db_falso):
    chamadas = instalar_datasus_db_falso()

    dm.initialize_database(["sinan", "sia_pa", "outra_coisa"])

    assert chamadas == [("sia_pa", dm.db_path)]


def test_initialize_lista_vazia_nao_chama_nada(dm, instalar_datasus_db_falso):
    chamadas = instalar_datasus_db_falso()

    dm.initialize_database([])

    assert chamadas == []


def test_initialize_erro_de_um_import_sobe_e_para_a_lista(dm, instalar_datasus_db_falso):
    chamadas = instalar_datasus_db_falso(falha_em="sih_rd")

    with pytest.raises(RuntimeError, match="falha simulada em sih_rd"):
        dm.initialize_database()

    # o anterior ao que falhou foi chamado, os seguintes não
    assert [nome for nome, _ in chamadas] == ["sim_do", "sih_rd"]


def test_initialize_sem_o_pacote_datasus_db_propaga_import_error(dm, monkeypatch):
    # None em sys.modules faz o "import datasus_db" levantar ImportError
    monkeypatch.setitem(sys.modules, "datasus_db", None)

    with pytest.raises(ImportError):
        dm.initialize_database()
