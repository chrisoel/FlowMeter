import pytest

from flowmeter.gui.rotatingcounter import RotatingCounter


def shown_digits(counter):
    canvas = counter.canvas
    return [canvas.itemcget(item, "text") for item in canvas.find_all()]


@pytest.mark.parametrize(
    ("value", "digits"), [(0, ["9", "0", "1"]), (5, ["4", "5", "6"]), (9, ["8", "9", "0"])]
)
def test_shows_value_between_its_neighbours(root, value, digits):
    assert shown_digits(RotatingCounter(root, 0, 0, initial_value=value)) == digits


def test_highlight_marks_decimal_places(root):
    plain = RotatingCounter(root, 0, 0)
    highlighted = RotatingCounter(root, 60, 0, highlight=True)
    assert plain.canvas.cget("highlightbackground") == "black"
    assert highlighted.canvas.cget("highlightbackground") == "red"


def test_mouse_clicks_turn_the_counter(root):
    counter = RotatingCounter(root, 0, 0, initial_value=9)
    root.update()

    counter.canvas.event_generate("<Button-1>")
    assert counter.get_value() == 0
    assert shown_digits(counter) == ["9", "0", "1"]

    counter.canvas.event_generate("<Button-3>")
    assert counter.get_value() == 9
    assert shown_digits(counter) == ["8", "9", "0"]


def test_set_value_updates_the_display(root):
    counter = RotatingCounter(root, 0, 0)
    counter.set_value(3)
    assert counter.get_value() == 3
    assert shown_digits(counter) == ["2", "3", "4"]
