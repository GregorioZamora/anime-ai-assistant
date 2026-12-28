import json

from scripts.import_anilist import import_titles


def fake_fetch(title: str, media_type: str) -> dict:
    return {"title": {"romaji": title, "english": None}, "genres": ["Sports"]}


def test_import_keeps_written_summaries(tmp_path) -> None:
    output = tmp_path / "extra.json"
    import_titles({"manga": ["Slam Dunk"]}, output, fake_fetch, pause_s=0)

    entries = json.loads(output.read_text(encoding="utf-8"))
    assert entries[0]["id"] == "slam-dunk-manga"
    entries[0]["synopsis_es"] = "Mi resumen."
    output.write_text(json.dumps(entries), encoding="utf-8")

    assert import_titles({"manga": ["Slam Dunk"]}, output, fake_fetch, pause_s=0) == []
    assert json.loads(output.read_text(encoding="utf-8"))[0]["synopsis_es"] == "Mi resumen."
