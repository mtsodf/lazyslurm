# Reusable UI widgets for curses
from collections import OrderedDict
import urwid


def item_chosen(button, elem):
    # Action to take when a row is selected
    print(f"Selected element: {elem}")


class ListFilterBox(urwid.LineBox):
    def __init__(self, list_dict, title=""):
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
            urwid.connect_signal(row_button, "click", item_chosen, elem)
            body.append(urwid.AttrMap(row_button, None, focus_map="reversed"))

        super().__init__(urwid.ListBox(urwid.SimpleFocusListWalker(body)), title=title)


def main():
    def unhandled(key):
        if key in ("q", "Q"):
            raise urwid.ExitMainLoop()

    list_filter = ListFilterBox(
        [{"nome": "Mateus", "idade": 35}, {"nome": "Érika"}], title="Alunos"
    )
    urwid.MainLoop(
        list_filter, palette=[("reversed", "standout", "")], unhandled_input=unhandled
    ).run()


if __name__ == "__main__":
    main()
