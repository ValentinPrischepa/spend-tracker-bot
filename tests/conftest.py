import pytest

from bot.db import Database


@pytest.fixture()
def tmp_db(tmp_path):
    database = Database(str(tmp_path / "test.db"))
    yield database
    database.close()
