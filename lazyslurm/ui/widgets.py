# Reusable UI widgets for curses
from collections import OrderedDict
import urwid


class ListFilterBox(urwid.LineBox):
    def __init__(self, list_dict, title=""):
        self.handlers = OrderedDict()
        self.columns = OrderedDict()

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
            urwid.connect_signal(row_button, "click", self.show_popup, elem)
            body.append(urwid.AttrMap(row_button, None, focus_map="reversed"))

        super().__init__(urwid.ListBox(urwid.SimpleFocusListWalker(body)), title=title)

    def show_popup(self, button, elem):
        options = [
            urwid.Button(key, on_press=self.handle_key_press, user_data=(key, elem))
            for key in self.handlers.keys()
        ]
        popup_body = urwid.ListBox(urwid.SimpleFocusListWalker(options))
        popup_overlay = urwid.Overlay(
            urwid.LineBox(popup_body, title="Choose Action"),
            self,
            align="center",
            width=("relative", 50),
            valign="middle",
            height=("relative", 50),
        )
        urwid.MainLoop(popup_overlay, palette=[("reversed", "standout", "")]).run()

    def handle_key_press(self, button, user_data):
        key, elem = user_data
        print(key, elem)
        if key in self.handlers:
            self.handlers[key](elem)
        raise urwid.ExitMainLoop()

    def add_handler(self, key, function):
        self.handlers[key] = function


def main():
    def unhandled(key):
        if key in ("q", "Q"):
            raise urwid.ExitMainLoop()

    list_filter = ListFilterBox(
        [{"nome": "Mateus", "idade": 35}, {"nome": "Érika"}], title="Alunos"
    )

    list_filter.add_handler("e", lambda x: print(x))
    list_filter.add_handler("d", lambda x: print(x))
    urwid.MainLoop(
        list_filter, palette=[("reversed", "standout", "")], unhandled_input=unhandled
    ).run()


if __name__ == "__main__":
    main()
