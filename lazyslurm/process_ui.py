import urwid
from process import commands
from ui.palettes import NORD_PALETTE
from ui.widgets import ListFilterBox


def unhandled(key):
    if key in ("q", "Q"):
        raise urwid.ExitMainLoop()


def main():
    processes = commands.get_processes()
    list_filter = ListFilterBox(processes, title="Processes")

    main_loop = urwid.MainLoop(
        urwid.AttrMap(list_filter, "background"),
        palette=NORD_PALETTE,
        unhandled_input=unhandled,
    )

    def kill_processes(processes):
        for process in processes:
            commands.kill_process(process["pid"])

    list_filter.add_handler("c", "Cancel Process (kill)", kill_processes)
    list_filter.main_loop = main_loop

    main_loop.run()


if __name__ == "__main__":
    main()
