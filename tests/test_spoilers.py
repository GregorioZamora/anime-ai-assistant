import pytest

from app.config import Settings
from app.services.answer_service import ask

OFFLINE = Settings(llm_api_key=None, database_url=None, _env_file=None)
QUESTION = "¿Karasuno vence a Shiratorizawa?"
SECRET = "haikyu-anime:ep60"


@pytest.mark.parametrize("progress", [None, {"Haikyu!!": 59}, {"Hunter x Hunter": 999}])
def test_spoilers_stay_hidden(progress: dict | None) -> None:
    assert SECRET not in ask(QUESTION, OFFLINE, progress).citations


def test_shown_once_reached() -> None:
    assert SECRET in ask(QUESTION, OFFLINE, {"haikyuu": 60}).citations
