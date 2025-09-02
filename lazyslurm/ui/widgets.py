# Reusable UI widgets for curses
import os
from collections import OrderedDict
from datetime import datetime

import urwid

from .palettes import NORD_PALETTE


def log(message):
    with open("log.txt", "a") as o:
        date = datetime.now().strftime("%H:%m:%S - %Y-%m-%d ")
        o.write(f"{date}: {message}\n")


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


class ListFilterBox(urwid.PopUpLauncher):
    """
    A reusable UI widget for curses-based applications.

    ListFilterBox is a specialized UI component that displays
    tabular data in a selectable list format, with features for
    filtering, selecting, and performing actions on rows.

    Attributes:
        main_loop: The urwid main loop controlling the UI rendering.
        handlers: A dictionary linking keys to their respective actions.
        columns_size: A dictionary defining the layout and column width of the table.
        items: The data to be displayed in the table as a list of dictionaries.
        selected_buttons: A set tracking currently selected rows.
        current_data: The data associated with the currently focused button.
    """

    HELP_POPUP = "HELP_POPUP"
    MESSAGE_POPUP = "MESSAGE_POPUP"

    def open_pop_up(self, **kwargs):
        self._pop_up_params = kwargs
        super().open_pop_up()

    def __init__(self, items, title="", column_key=None):
        """
        Initialize the ListFilterBox with a given list of dictionaries and an optional title.

        Args:
            items (list): The data to be displayed in the table, represented as a list of dictionaries.
            title (str): The title to display on the top of the ListFilterBox.

        Attributes:
            main_loop: Placeholder for the urwid main loop controlling UI rendering.
            handlers: A dictionary mapping keys to their respective actions and descriptions.
            columns_size: A dictionary defining the layout and column widths of the table.
            items: The data displayed in the table as a list of dictionaries.
            selected_buttons: A set tracking currently selected rows.
            current_data: The data associated with the focused button.
            column_key: An optional key used to uniquely identify rows for selection and deselection.
        """
        self.main_loop = None
        self.handlers = OrderedDict()
        self.columns_size = OrderedDict()
        self.items = items
        self.selected_buttons = set()  # Attribute to track selected buttons
        self.current_data = (
            None  # Attribute to track the data associated with the focused button
        )
        self.column_key = column_key
        body = self._construct_body(items)
        self.list_walker = urwid.SimpleFocusListWalker(body)

        self._pop_up_params = None
        self.list_box = urwid.ListBox(self.list_walker)
        self.line_box = urwid.LineBox(self.list_box, title=title)

        super().__init__(self.line_box)

    def _current_selected_count(self):
        """
        Return the number of currently selected rows/buttons.

        Returns:
            int: Number of selected rows.
        """
        return len(self.selected_buttons)

    def update_data(self, new_items):
        self.items = new_items
        self._refresh_buttons()

    def _refresh_buttons(self):
        """
        Refresh the buttons in the ListFilterBox.

        This method updates the body of the ListFilterBox with the current
        data in `items`, ensuring that any changes are reflected in the UI.
        """
        # Clear the body and reconstruct it with updated data
        body = self._construct_body(self.items)
        self.list_walker = urwid.SimpleFocusListWalker(body)
        self.list_box.body = self.list_walker

    def _construct_body(self, items):
        """
        Construct the body of the ListFilterBox.

        This method creates a table structure with headers and rows based on the provided
        list of dictionaries. Each dictionary represents a row, and its keys determine
        the column names.

        Args:
            items (list): A list of dictionaries, where each dictionary represents a row
                             of data in the table.

        Returns:
            list: A list of urwid widgets representing the table header and rows.
        """
        for dict_ in items:
            for key, value in dict_.items():
                value_str = str(value)
                self.columns_size[key] = max(
                    len(value_str), self.columns_size.get(key, len(key) + 1)
                )

        # Building table header with column titles
        columns_str = " | ".join(
            f"{key.ljust(self.columns_size[key])}" for key in self.columns_size.keys()
        )
        divider = "-+-".join(
            "-" * self.columns_size[key] for key in self.columns_size.keys()
        )
        divider = f"+-{divider}+"
        columns_str = f"| {columns_str}|"
        body = [urwid.Text(columns_str), urwid.Text(divider)]
        # Creating rows for each dictionary entry
        for elem in items:
            row = [
                str(elem.get(col, "")).ljust(self.columns_size[col])
                for col in self.columns_size
            ]
            row_button = urwid.Button(" | ".join(row) + "|")
            body.append(urwid.AttrMap(row_button, None, focus_map="reversed"))

        return body

    def create_pop_up(self):
        pop_up_type = self._pop_up_params["pop_up_type"]
        if pop_up_type == self.HELP_POPUP:
            pop_up = PopUpDialog(self._help_message(), title="Help")
        elif pop_up_type == self.MESSAGE_POPUP:
            pop_up = PopUpDialog(self._pop_up_params["message"])
        else:
            raise NotImplementedError(f"Popup type {pop_up_type} does not exist.")
        urwid.connect_signal(pop_up, "close", lambda button: self.close_pop_up())
        return pop_up

    def _help_message(self):
        message = ""
        for key in self.handlers:
            description = self.handlers[key]["description"]
            message += f"{key}: {description}\n"
        return message

    def get_pop_up_parameters(self):
        terminal_width, terminal_height = os.get_terminal_size()
        overlay_width = 32
        overlay_height = 10
        left = (terminal_width - overlay_width) // 2
        top = (terminal_height - overlay_height) // 2
        return {
            "left": left,
            "top": top,
            "overlay_width": overlay_width,
            "overlay_height": overlay_height,
        }

    def handle_key_press(self, button, user_data):
        """
        Handle key press events for the action buttons.

        Args:
            button (urwid.Button): The button that was interacted with.
            user_data (tuple): A tuple containing the key and the element data.

        This method triggers the corresponding handler callback for the key pressed.
        """
        key, elem = user_data

        if key in self.handlers:
            self.handlers[key]["callback"](elem)

        self.main_loop.widget = self

    def keypress(self, size, key):
        """
        Process user key inputs.

        Args:
        size (tuple): The available screen size for rendering.
        key (str): The key pressed by the user.

        This method handles keypress events, allowing for selection of rows or passing
        unhandled keypresses to the parent class. It also supports navigation using vi keys.
        """
        if key in ("j", "down"):
            return super().keypress(size, "down")
        elif key in ("k", "up"):
            return super().keypress(size, "up")
        elif key in ("h", "left"):
            return super().keypress(size, "left")
        elif key in ("l", "right"):
            return super().keypress(size, "right")
        elif key == "?":
            self.open_pop_up(pop_up_type=self.HELP_POPUP)
        elif key == " " or key == "enter":
            focus_widget, focus_position = self.list_walker.get_focus()
            self.current_data = self.items[
                focus_position - 2
            ]  # Adjust for header and divider
            self.toggle_selection(focus_widget.original_widget, self.current_data)
        elif key in ("a", "A"):
            # Select all lines
            self.select_all()
        elif key in ("u", "U"):
            # Unselect all lines
            self.unselect_all()
        elif key.lower() in self.handlers:
            items_selected = [dict(row_tuple) for row_tuple in self.selected_buttons]
            if not items_selected and len(self.items) > 0:
                # get current focus
                focus_widget, focus_position = self.list_walker.get_focus()
                if focus_position >= 2:
                    items_selected = [self.items[focus_position - 2]]

            self.handlers[key.lower()]["callback"](items_selected)
        else:
            return super().keypress(size, key)

    def select_all(self):
        """
        Select all rows in the ListFilterBox.
        """
        for idx, widget in enumerate(self.list_walker[2:], start=0):
            if isinstance(widget, urwid.AttrMap):
                button = widget.original_widget
                row_data = self.items[idx]
                row_key = self.get_row_key(row_data)
                if row_key not in self.selected_buttons:
                    self._select_button(True, button, row_data)

    def unselect_all(self):
        """
        Unselect all rows in the ListFilterBox.
        """
        for idx, widget in enumerate(self.list_walker[2:], start=0):
            if isinstance(widget, urwid.AttrMap):
                button = widget.original_widget
                row_data = self.items[idx]
                row_key = self.get_row_key(row_data)
                if row_key in self.selected_buttons:
                    self._select_button(False, button, row_data)

    def add_handler(self, key, description, callback):
        """
        Add a handler for a specific key input.

        Args:
            key (str): The key associated with the action.
            description (str): A description of the action performed by the handler.
            callback (callable): The function to be executed when the key is pressed.

        This method maps a key to its corresponding action and description, allowing
        for interactive functionality within the ListFilterBox.
        """
        self.handlers[key] = {"callback": callback, "description": description}

    def toggle_selection(self, button, row_data):
        """
        Toggle the selection state of a given row in the ListFilterBox.

        Args:
            button (urwid.Button): The button widget corresponding to the row.
            row_data (dict): The data dictionary associated with the row.

        This method toggles the selection state of a row, visually updating the button's
        appearance and internally tracking the selected rows.
        """
        row_key = self.get_row_key(row_data)
        self._select_button(row_key not in self.selected_buttons, button, row_data)

    def _select_button(self, select, button, row_data):
        """
        Select or unselect a button representing a row and update its visual state.

        Args:
            select (bool): Whether to select or unselect the button.
            button (urwid.Button): The button widget.
            row_data (dict): The data dictionary associated with the row.
        """
        row_key = self.get_row_key(row_data)
        if select:
            self.selected_buttons.add(row_key)
            button.set_label(f"* {button.get_label()} *")  # Highlight selected button
        else:
            self.selected_buttons.remove(row_key)
            button.set_label(
                button.get_label().strip("*").strip()
            )  # Reset button appearance

    def get_row_key(self, row):
        """
        Retrieve a unique key for a given row of data.

        This method uses the `column_key` attribute to obtain a unique identifier for
        a row. If `column_key` is not defined, it defaults to using a tuple of the
        row's items.

        Args:
            row (dict): A dictionary representing a row of data.

        Returns:
            The unique key for the row, either by `column_key` or as a tuple of items.
        """
        if self.column_key is None:
            return tuple(row.items())

        return row[self.column_key]


def main():
    """
    Entry point for the UI application.

    This function initializes the ListFilterBox with sample data and sets up key handlers.
    It also starts the urwid MainLoop to render the UI and handle user interactions.
    """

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

    main_loop = urwid.MainLoop(
        urwid.AttrMap(list_filter, "background"),
        palette=NORD_PALETTE,
        unhandled_input=unhandled,
        pop_ups=True,
    )

    def export(students):
        with open("students.txt", "w") as o:
            for student in students:
                o.write(f"{student}\n")
        list_filter.open_pop_up(
            pop_up_type=ListFilterBox.MESSAGE_POPUP,
            message="Students written on students.txt file",
        )

    list_filter.add_handler("w", "Export students to file", export)
    list_filter.add_handler("s", "Show Details", lambda x: print(x))

    list_filter.main_loop = main_loop

    main_loop.run()


if __name__ == "__main__":
    main()
