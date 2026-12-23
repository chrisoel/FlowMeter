import tkinter as tk


class RotatingCounter:
    def __init__(
        self, root: tk.Misc, x: int, y: int, initial_value: int = 0, highlight: bool = False
    ) -> None:
        self.canvas = tk.Canvas(root, width=50, height=150, bg="black", highlightthickness=2)
        self.canvas.place(x=x, y=y)
        self.canvas.config(highlightbackground="red" if highlight else "black")
        self.current_value = initial_value
        self.render_counter()
        self.canvas.bind("<Button-1>", self.scroll_up)
        self.canvas.bind("<Button-3>", self.scroll_down)

    def render_counter(self) -> None:
        previous_value = (self.current_value - 1) % 10
        next_value = (self.current_value + 1) % 10
        self.canvas.delete("all")
        self.canvas.create_text(25, 25, text=previous_value, fill="gray", font=("Arial", 24))
        self.canvas.create_text(25, 75, text=self.current_value, fill="white", font=("Arial", 32))
        self.canvas.create_text(25, 125, text=next_value, fill="gray", font=("Arial", 24))

    def scroll_up(self, _event: object = None) -> None:
        self.set_value((self.current_value + 1) % 10)

    def scroll_down(self, _event: object = None) -> None:
        self.set_value((self.current_value - 1) % 10)

    def set_value(self, value: int) -> None:
        self.current_value = value
        self.render_counter()

    def get_value(self) -> int:
        return self.current_value
