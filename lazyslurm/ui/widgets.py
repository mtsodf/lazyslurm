# Reusable UI widgets for curses
from collections import OrderedDict
import urwid


class ListFilterBox(urwid.LineBox):
    def __init__(self, list_dict, title=""):
        self.main_loop = None
        self.handlers = OrderedDict()
        self.columns = OrderedDict()
        self.list_dict = list_dict
        body = self._construct_body(list_dict)
        super().__init__(urwid.ListBox(urwid.SimpleFocusListWalker(body)), title=title)

    def refresh_buttons(self):
        # Clear the body and reconstruct it with updated data
        self.body = self._construct_body(self.list_dict)
        self.original_widget.body = urwid.SimpleFocusListWalker(self.body)

    def _construct_body(self, list_dict):
        for dict_ in list_dict:
            for key, value in dict_.items():
                value_str = str(value)
                self.columns[key] = max(
                    len(value_str), self.columns.get(key, len(key) + 1)
                )

        # Building table header with column titles
        columns_str = " | ".join(
            f"{key.ljust(self.columns[key])}" for key in self.columns.keys()
        )
        divider = "-+-".join("-" * self.columns[key] for key in self.columns.keys())
        divider = f"+-{divider}+"
        columns_str = f"| {columns_str}|"
        body = [urwid.Text(columns_str), urwid.Text(divider)]

        # Creating rows for each dictionary entry
        for elem in list_dict:
            row = [
                str(elem.get(col, "")).ljust(self.columns[col]) for col in self.columns
            ]
            row_button = urwid.Button(" | ".join(row) + "|")
            urwid.connect_signal(row_button, "click", self.show_popup, user_args=[elem])
            body.append(urwid.AttrMap(row_button, None, focus_map="reversed"))
        return body

    def show_popup(self, button, elem):
        options = [
            urwid.Button(
                f"{key}: {self.handlers[key]['description']}",
                self.handle_key_press,
                user_data=(key, elem),
            )
            for key in self.handlers.keys()
        ]

        popup_body = urwid.ListBox(urwid.SimpleFocusListWalker(options))
        self.popup = urwid.Overlay(
            urwid.LineBox(popup_body, title="Choose Action"),
            self,
            align="center",
            width=("relative", 50),
            valign="middle",
            height=("relative", 50),
        )

        self.main_loop.widget = self.popup

    def handle_key_press(self, button, user_data):
        key, elem = user_data

        if key in self.handlers:
            self.handlers[key]["callback"](elem)

        self.main_loop.widget = self

    def add_handler(self, key, description, callback):
        self.handlers[key] = {"callback": callback, "description": description}


def main():
    def unhandled(key):
        if key in ("q", "Q"):
            raise urwid.ExitMainLoop()

    list_filter = ListFilterBox(
        [
            {"nome": "Mateus", "idade": 35, "profissão": "Engenheiro"},
            {"nome": "Érika", "profissão": "Médica"},
        ],
        title="Profissionais",
    )

    other_values = [
        {"nome": "Mateus", "idade": 35, "profissão": "Engenheiro"},
        {"nome": "Érika", "profissão": "Médica"},
        {"nome": "Beatriz", "idade": 0, "profissão": "Estudante"},
    ]

    def ref_test(x):
        list_filter.list_dict = other_values
        list_filter.refresh_buttons()

    list_filter.add_handler("c", "Cancel Job", ref_test)
    list_filter.add_handler("s", "Show Details", lambda x: print(x))

    main_loop = urwid.MainLoop(
        list_filter, palette=[("reversed", "standout", "")], unhandled_input=unhandled
    )

    list_filter.main_loop = main_loop

    main_loop.run()


if __name__ == "__main__":
    main()
