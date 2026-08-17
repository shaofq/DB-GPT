from unittest import mock

from dbgpt_serve.datasource.manages.connect_config_db import ConnectConfigDao


def _dao_with_mock_session():
    dao = ConnectConfigDao.__new__(ConnectConfigDao)
    session = mock.MagicMock()
    session.execute.return_value.cursor.description = [("db_name",)]
    session.execute.return_value.cursor.fetchall.return_value = []
    dao.get_raw_session = mock.MagicMock(return_value=session)  # type: ignore
    return dao, session


def test_get_db_list_binds_parameters():
    dao, session = _dao_with_mock_session()
    dao.get_db_list(db_name="db' or '1'='1", user_id="u1")

    statement, params = session.execute.call_args[0]
    sql = str(statement)
    assert ":db_name" in sql and ":user_id" in sql
    assert "or '1'='1" not in sql
    assert params == {"user_id": "u1", "db_name": "db' or '1'='1"}


def test_get_db_list_without_filters_has_no_where_clause():
    dao, session = _dao_with_mock_session()
    dao.get_db_list()

    statement, params = session.execute.call_args[0]
    assert str(statement) == "SELECT * FROM connect_config"
    assert params == {}


def test_update_db_info_binds_parameters():
    dao, session = _dao_with_mock_session()
    dao.get_db_config = mock.MagicMock(return_value={"db_name": "db1"})  # type: ignore

    dao.update_db_info(
        db_name="db1",
        db_type="mysql",
        db_host="127.0.0.1",
        db_port=3306,
        db_user="root",
        db_pwd="pwd",
        comment="c' where '1'='1",
    )

    statement, params = session.execute.call_args[0]
    sql = str(statement)
    assert ":db_pwd" in sql and ":db_name" in sql
    assert "where '1'='1" not in sql
    assert params["comment"] == "c' where '1'='1"
    assert params["db_name"] == "db1"
