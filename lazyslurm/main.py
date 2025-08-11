import urwid

# ---------- Styles ----------
PALETTE = [
    ("bg", "", "", "", "g7", "light blue"),
    ("menu", "light gray", "", "", "", ""),
    ("menu_focus", "white", "dark blue"),
    ("title", "yellow,bold", "", "", "", ""),
    ("panel", "light gray", "", "", "", ""),
    ("panel_title", "light cyan,bold", "", "", "", ""),
    ("hint", "dark gray", "", "", "", ""),
]


# ---------- Auxiliary Widgets ----------
def selectable_text(label):
    txt = urwid.Text(label)
    return urwid.AttrMap(urwid.SelectableIcon(label, 0), "menu", "menu_focus")


def linebox(widget, title):
    return urwid.LineBox(widget, title=title)


# ---------- Dynamic Content ----------
class App:
    def __init__(self):
        # Left menu
        self.menu_items = [
            "Dashboard",
            "Clientes",
            "Relatórios",
            "Configurações",
            "Ajuda",
            "Sair",
        ]
        body = [selectable_text(i) for i in self.menu_items]
        self.menu_listbox = urwid.ListBox(urwid.SimpleFocusListWalker(body))
        # self.menu_listbox = urwid.SimpleFocusListWalker(body)
        self.menu_box = linebox(self.menu_listbox, "  MENU  ")

        # Right panels (top and bottom)
        self.top_text = urwid.Text(
            ("panel", "Selecione um item do menu…"), align="left"
        )
        self.bot_text = urwid.Text(
            (
                "panel",
                "Dicas:\n- Use ↑/↓ para navegar\n- Enter para selecionar\n- Tab alterna foco\n- q para sair",
            ),
            align="left",
        )
        self.top_panel = linebox(
            urwid.Filler(self.top_text, valign="top"),
            "  Painel Superior  ",
        )
        self.bot_panel = linebox(
            urwid.Filler(self.bot_text, valign="top"), "  Painel Inferior  "
        )

        # Stacks the two panels
        self.right_pile = urwid.Pile(
            [
                ("weight", 1, self.top_panel),
                ("weight", 1, self.bot_panel),
            ]
        )

        # Columns: fixed menu on the left, weighted panels on the right
        self.columns = urwid.Columns(
            [
                ("fixed", 24, self.menu_box),
                ("weight", 1, self.right_pile),
            ],
            dividechars=1,
            min_width=16,
        )

        # Footer with tips
        footer = urwid.AttrMap(
            urwid.Text(
                ("hint", "↑/↓ navega • Enter seleciona • Tab alterna foco • q sai"),
                align="center",
            ),
            "bg",
        )

        # General frame
        self.frame = urwid.Frame(body=self.columns, footer=footer)

        # Main loop
        self.loop = urwid.MainLoop(
            urwid.AttrMap(self.frame, "bg"),
            PALETTE,
            unhandled_input=self.unhandled,
        )
        self.loop.screen.set_terminal_properties(colors=256)

        # Connects the "enter" handler in the menu
        urwid.connect_signal(
            self.menu_listbox.body, "modified", lambda: None
        )  # prevents signal garbage collection (no-op)

    # Updates panels when an item is "executed"
    def on_select(self, label):
        if label == "Sair":
            raise urwid.ExitMainLoop()

        self.top_text.set_text(
            (
                "panel",
                f"Você selecionou: {label}\n\n"
                "Este é o painel superior. Aqui você pode mostrar dados, tabelas, logs, etc.",
            )
        )
        self.bot_text.set_text(
            (
                "panel",
                f"Conteúdo relacionado a '{label}' no painel inferior.\n\n"
                "Mais informações, status, ações ou detalhes aparecem aqui.",
            )
        )

    # Trata teclas globais e interação do menu
    def unhandled(self, key):
        if key == "?":
            help_text = (
                "Help Menu:\n\n"
                "- Use ↑/↓ to navigate\n"
                "- Enter to select\n"
                "- Tab to switch focus\n"
                "- 'q' to quit\n"
                "- '?' to show this help menu"
            )
            help_popup = urwid.Text(help_text, align="center")
            popup = urwid.LineBox(help_popup, title="  HELP  ")
            overlay = urwid.Overlay(
                popup,
                self.frame,
                align="center",
                width=("relative", 50),
                valign="middle",
                height=("relative", 30),
            )
            urwid.MainLoop(overlay, PALETTE).run()
        elif key in ("q", "Q"):
            raise urwid.ExitMainLoop()
        elif key == "tab":
            # toggles focus between column 0 (menu) and column 1 (panels)
            focus_col = self.columns.get_focus_column()
            self.columns.set_focus_column(1 if focus_col == 0 else 0)
        elif key == "enter":
            # gets the focused item in the menu
            if self.columns.get_focus_column() == 0:
                focus_widget, idx = self.menu_listbox.get_focus()
                if idx is not None:
                    label = self.menu_items[idx]
                    self.on_select(label)

    def run(self):
        self.loop.run()


if __name__ == "__main__":
    App().run()
