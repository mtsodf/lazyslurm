import urwid
from .tab_widgets import TabColumns, TabPile


class PopUpDialog(urwid.WidgetWrap):
    signals = ["close"]

    def __init__(self, text="", title=None):
        close_button = urwid.Button("Press Any Key to close.")
        urwid.connect_signal(close_button, "click", lambda button: self._emit("close"))

        pile = urwid.Pile(
            [
                urwid.Text(text),
                close_button,
            ]
        )
        linebox = urwid.LineBox(pile, title=title)
        super().__init__(urwid.AttrMap(urwid.Filler(linebox), "popup"))


class FilterPopup(urwid.WidgetWrap):
    signals = ["apply", "cancel"]

    def __init__(self, columns, current_filters=None):
        """
        Initialize the FilterPopup with column names and optional current filters.

        Args:
            columns (list): List of column names to create filter inputs for
            current_filters (dict): Optional dictionary of current filter values
        """
        self.columns = columns
        self.filter_inputs = {}
        current_filters = current_filters or {}

        # Create input fields for each column
        filter_widgets = []
        filter_widgets.append(
            urwid.Text("Enter regex patterns for filtering (leave empty to ignore):")
        )
        filter_widgets.append(urwid.Divider())

        max_size = max([len(c) for c in columns])

        for column in columns:
            # Create label and input field for each column
            current_value = current_filters.get(column, "")
            input_field = urwid.Edit(f"{column:{max_size}}: ", current_value)
            self.filter_inputs[column] = input_field
            filter_widgets.append(input_field)

        filter_widgets.append(urwid.Divider())

        # Create buttons
        self.apply_button = urwid.Button("Apply Filters", align="center")
        self.cancel_button = urwid.Button("Cancel", align="center")
        self.clear_button = urwid.Button("Clear All", align="center")

        urwid.connect_signal(self.apply_button, "click", self._on_apply)
        urwid.connect_signal(self.cancel_button, "click", self._on_cancel)
        urwid.connect_signal(self.clear_button, "click", self._on_clear)

        self.button_row = TabColumns(
            [
                ("weight", 1, urwid.AttrMap(self.apply_button, "button")),
                ("weight", 1, urwid.AttrMap(self.cancel_button, "button")),
                ("weight", 1, urwid.AttrMap(self.clear_button, "button")),
            ]
        )

        filter_widgets.append(self.button_row)

        # Create the main pile widget
        self.pile = TabPile(filter_widgets)
        linebox = urwid.LineBox(self.pile, title="Filter Columns")

        super().__init__(urwid.AttrMap(urwid.Filler(linebox), "popup"))

    def _on_apply(self, button):
        """Handle apply button click"""
        filters = {}
        for column, input_field in self.filter_inputs.items():
            filter_text = input_field.get_edit_text().strip()
            if filter_text:
                filters[column] = filter_text
        self._emit("apply", filters)

    def _on_cancel(self, button):
        """Handle cancel button click"""
        self._emit("cancel")

    def _on_clear(self, button):
        """Handle clear button click"""
        for input_field in self.filter_inputs.values():
            input_field.set_edit_text("")

    def keypress(self, size, key):
        """Handle key presses in the filter popup"""
        if key == "enter":
            # Apply filters when Enter is pressed
            self._on_apply(None)
            return None
        elif key == "esc":
            # Cancel when Escape is pressed
            self._on_cancel(None)
            return None
        else:
            return super().keypress(size, key)
