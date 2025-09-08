import urwid
from slurm import commands
from ui.palettes import NORD_PALETTE
from ui.widgets import ListFilterBox, LogPanel


def unhandled(key):
    if key in ("q", "Q"):
        raise urwid.ExitMainLoop()


def main():
    def export(jobs):
        with open("jobs.txt", "w") as o:
            for job in jobs:
                o.write(f"{job}\n")
        list_filter.open_pop_up(
            pop_up_type=ListFilterBox.MESSAGE_POPUP, message="Jobs exported succesfully"
        )

    jobs = commands.squeue()
    list_filter = ListFilterBox(jobs, title="JOBS")

    log_panel = LogPanel()
    pile = urwid.Pile([list_filter, (10, log_panel)])

    main_loop = urwid.MainLoop(
        urwid.AttrMap(pile, "background"),
        palette=NORD_PALETTE,
        unhandled_input=unhandled,
        pop_ups=True,
    )

    def refresh_jobs(dummy=None):
        jobs = commands.squeue()
        list_filter.update_data(jobs)

    def cancel_jobs(jobs):
        for job in jobs:
            commands.scancel(job["JOBID"])
        refresh_jobs()

    urwid.connect_signal(list_filter, "log", log_panel.log)

    list_filter.add_handler("w", "Export jobs to file", export)
    list_filter.add_handler("r", "Refresh Jobs", refresh_jobs)
    list_filter.add_handler("c", "Cancel Job", cancel_jobs, confirmation=True)

    list_filter.main_loop = main_loop

    main_loop.run()


if __name__ == "__main__":
    main()
