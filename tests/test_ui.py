"""Offline Streamlit interactions. No network access or user key needed."""
from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

import agent
from tests.test_agent import FakeBackend, route


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "offline-placeholder")
    monkeypatch.setattr(agent, "GeminiBackend", Mock())
    page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=10).run()
    assert not page.exception
    return page


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_language_sample_and_reset(app):
    click(app, "Run agent")
    assert app.warning
    app.selectbox[0].select("Arabic · extraction").run()
    assert "عمّان" in app.text_area(key="source").value
    app.radio[0].set_value("العربية").run()
    assert "عمّان" in app.text_area(key="source").value
    click(app, "مسح")
    assert app.text_area(key="source").value == ""


def test_chain_and_stale_results(app):
    fake = FakeBackend(route(["correct", "summarize"]), "Corrected", "A summary.")
    fake.client = Mock()
    agent.GeminiBackend.return_value = fake
    app.selectbox[0].select("English · multi-task").run()
    click(app, "Run agent")
    assert len(app.expander) == 2
    assert len(app.get("download_button")) == 2
    fake.client.close.assert_called_once()
    app.text_area(key="source").set_value("Updated").run()
    assert app.warning and not app.get("download_button")


def test_error_redaction(app):
    error = RuntimeError("sensitive exception")
    error.code = 503
    agent.GeminiBackend.return_value.generate.side_effect = error
    app.selectbox[0].select("English · classification").run()
    click(app, "Run agent")
    assert "temporarily" in app.error[0].value
    assert "sensitive" not in app.error[0].value

def test_entity_table_separate_from_copyable_text(app):
    import json
    info = {f: [] for f in agent.FIELDS}
    info["names"] = ["**سارة**", "عمر"]
    fake = FakeBackend(route(["extract", "rewrite"]), json.dumps(info), "**مرحباً** بكم.")
    fake.client = Mock()
    agent.GeminiBackend.return_value = fake
    app.selectbox[0].select("Arabic · extraction").run()
    app.radio[0].set_value("العربية").run()
    click(app, "تنفيذ")
    assert app.code[0].value == "مرحباً بكم."
    assert app.dataframe[0].value.iloc[0].tolist() == ["الأسماء", "سارة، عمر"]
    assert len(app.expander) == 2
    assert len(app.get("download_button")) == 2
