"""Résumé d'une fin de nettoyage, commun aux notifications du téléphone et de Home Assistant."""

from datetime import datetime

from custom_components.dreame_control.control.task_summary import TEXTS, area_time, finished_line, is_false_start

END = datetime(2026, 12, 13, 15, 43, 7)


def test_every_language_gives_end_time_area_and_duration():
    for language in TEXTS:
        line = finished_line(language, 21, 34, END)
        assert "15:43" in line and "21 m²" in line and "34 min" in line, language


def test_regional_and_unknown_languages():
    assert finished_line("en-GB", 9, 4, END) == "Finished at 15:43: 9 m² in 4 min."
    # Variante sans fichier de traduction : le titre amont est en anglais, la ligne sans mots.
    assert finished_line("es-419", 9, 4, END) == "15:43 · 9 m² · 4 min"
    assert finished_line(None, 9, 4, END) == "Finished at 15:43: 9 m² in 4 min."
    # Langue non traduite : sans mots, pour ne pas mêler l'anglais au titre traduit.
    assert finished_line("pt-BR", 9, 4, END) == "15:43 · 9 m² · 4 min"
    assert finished_line("pl", None, 4, END) == "15:43 · ? m² · 4 min"


def test_phone_text_unchanged():
    assert area_time("fr", 21, 34) == "21 m² en 34 min"
    assert area_time("en", None, 0) == "? m² in 0 min"


def test_false_start():
    assert is_false_start(0, 0) and is_false_start("0", "0.0")
    assert not is_false_start(0, 3) and not is_false_start(5, 0)
    assert not is_false_start(None, None) and not is_false_start("abc", 0)
