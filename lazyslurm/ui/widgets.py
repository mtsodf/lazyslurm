# Reusable UI widgets for curses
from collections import OrderedDict
import urwid


def item_chosen(button, elem):
    pass


class ListFilterBox(urwid.LineBox):
    def __init__(self, list_dict, title=""):
        self.columns = OrderedDict()

        for dict_ in list_dict:
            for key, value in dict_.items():
                value_str = str(value)
                self.columns[key] = max(len(value_str), self.columns.get(key, -1))

        columns_str = " ".join(self.columns)
        body = [urwid.Text(columns_str), urwid.Divider()]

        for elem in list_dict:
            button = urwid.Button(elem["nome"])
            urwid.connect_signal(button, "click", item_chosen, elem)
            body.append(urwid.AttrMap(button, None, focus_map="reversed"))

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
