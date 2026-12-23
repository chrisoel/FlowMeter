import subprocess
import sys
import tkinter as tk
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from flowmeter.gui.datadisplay import DataDisplayGUI
from flowmeter.logic.energyprovider import EnergyProvider

ROOT = Path(__file__).resolve().parent.parent
DELETE = "Ausgewählten Eintrag löschen"
DATA = [
    (3, "2025-03-01 12:00:00", 30.5),
    (2, "2025-02-01 12:00:00", 20),
    (1, "2025-01-01 12:00:00", 10.5),
]


@pytest.fixture
def deleted():
    return []


@pytest.fixture
def gui(root, deleted):
    def delete(record_id):
        deleted.append(record_id)
        return True

    return DataDisplayGUI(tk.Toplevel(root), "Gasdaten anzeigen", DATA, delete)


def table_ids(gui):
    return [int(gui.tree.item(item, "values")[0]) for item in gui.tree.get_children()]


def select(gui, *ids):
    gui.tree.selection_set(
        [item for item in gui.tree.get_children() if int(gui.tree.item(item, "values")[0]) in ids]
    )


def close_with_window_button(window):
    """Löst aus, was der Schließen-Knopf der Titelleiste auslöst."""
    window.tk.call(window.protocol("WM_DELETE_WINDOW"))


def lines(gui):
    (ax,) = gui.create_figure().axes
    return {line.get_label(): line for line in ax.get_lines()}


def test_table_shows_all_records(gui):
    assert gui.root.title() == "Gasdaten anzeigen"
    rows = [gui.tree.item(item, "values") for item in gui.tree.get_children()]
    assert [tuple(str(value) for value in row) for row in rows] == [
        ("3", "2025-03-01 12:00:00", "30.5"),
        ("2", "2025-02-01 12:00:00", "20"),
        ("1", "2025-01-01 12:00:00", "10.5"),
    ]


def test_plot_shows_readings_in_order_of_time(gui):
    assert gui.plot_window.title() == "Datenverlauf"
    assert list(lines(gui)) == ["Verbrauchsdaten"]
    assert list(lines(gui)["Verbrauchsdaten"].get_ydata()) == [10.5, 20, 30.5]


def test_plot_shows_monthly_targets(root):
    provider = EnergyProvider()
    provider.add_provider("electricity", 2400, "2025-01-01")
    provider.add_provider("gas", 12000, "2025-01-01")

    gui = DataDisplayGUI(tk.Toplevel(root), "Test", DATA, lambda _id: True)

    assert gui.energy_targets == {"electricity": 200.0, "gas": 1000.0}
    assert list(lines(gui)["Ziel (Strom)"].get_ydata()) == [200.0, 200.0]
    assert list(lines(gui)["Ziel (Gas)"].get_ydata()) == [1000.0, 1000.0]


def test_unreadable_targets_do_not_block_the_window(root, monkeypatch, capsys):
    def fail(_self, _energy_type):
        raise ValueError("kaputt")

    monkeypatch.setattr(EnergyProvider, "get_provider", fail)
    gui = DataDisplayGUI(tk.Toplevel(root), "Test", DATA, lambda _id: True)
    assert gui.energy_targets == {"electricity": None, "gas": None}
    assert "Fehler beim Laden der Energieziele: kaputt" in capsys.readouterr().out


def test_figures_are_not_kept_by_pyplot(gui):
    assert gui.plot_window.winfo_exists()
    assert plt.get_fignums() == []


def test_delete_removes_selected_records(gui, dialogs, press, deleted):
    old_plot = gui.plot_window
    select(gui, 1, 3)
    press(gui.root, DELETE)

    assert deleted == [3, 1]
    assert table_ids(gui) == [2]
    assert gui.data == [DATA[1]]
    assert [kind for kind, _, _ in dialogs.shown] == ["askyesno"]
    assert not old_plot.winfo_exists()
    assert gui.plot_window.winfo_exists()


def test_delete_last_record_leaves_empty_plot(gui, dialogs, press):
    select(gui, 1, 2, 3)
    press(gui.root, DELETE)
    assert table_ids(gui) == []
    assert gui.plot_window.winfo_exists()


def test_delete_without_selection_warns(gui, dialogs, press, deleted):
    press(gui.root, DELETE)
    assert [kind for kind, _, _ in dialogs.shown] == ["showwarning"]
    assert deleted == []


def test_delete_can_be_cancelled(gui, dialogs, press, deleted):
    dialogs.answer = False
    select(gui, 2)
    press(gui.root, DELETE)
    assert deleted == []
    assert table_ids(gui) == [3, 2, 1]


def test_failed_delete_keeps_the_record(root, dialogs, press):
    gui = DataDisplayGUI(tk.Toplevel(root), "Test", DATA, lambda _id: False)
    select(gui, 2)
    press(gui.root, DELETE)
    assert table_ids(gui) == [3, 2, 1]
    assert gui.data == DATA


def test_closed_plot_is_only_hidden(gui):
    close_with_window_button(gui.plot_window)
    assert gui.plot_window.state() == "withdrawn"


def test_plot_can_be_closed_after_delete(root, gui, dialogs, press, monkeypatch):
    errors = []
    monkeypatch.setattr(root, "report_callback_exception", lambda *error: errors.append(error))
    select(gui, 2)
    press(gui.root, DELETE)

    close_with_window_button(gui.plot_window)
    gui.root.geometry("800x500")
    root.update()

    assert gui.plot_window.state() == "withdrawn"
    assert errors == []


def test_plot_follows_the_table_only_when_the_window_changes(root, gui, monkeypatch):
    root.update()
    calls = []
    monkeypatch.setattr(gui, "update_plot_window_position", lambda: calls.append(1))

    gui.tree.event_generate("<Configure>")
    assert calls == []

    gui.root.event_generate("<Configure>")
    assert calls == [1]


def test_module_works_on_its_own():
    # messagebox muss auch ohne die anderen Fenster geladen sein.
    code = "import flowmeter.gui.datadisplay, tkinter; tkinter.messagebox.showwarning"
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)
