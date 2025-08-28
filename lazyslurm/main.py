import urwid
from slurm import commands
from ui.palettes import NORD_PALETTE
from ui.widgets import ListFilterBox, Popup


def unhandled(key):
    if key in ("q", "Q"):
        raise urwid.ExitMainLoop()


def main():
    def export(jobs):
        with open("jobs.txt", "w") as o:
            for job in jobs:
                o.write(f"{job}\n")

        Popup(
            main_loop, urwid.Text("Jobs Succesfully exported", align="center")
        ).popup()

    jobs = commands.squeue()
    list_filter = ListFilterBox(jobs, title="JOBS")

    main_loop = urwid.MainLoop(
        urwid.AttrMap(list_filter, "background"),
        palette=NORD_PALETTE,
        unhandled_input=unhandled,
    )

    def refresh_jobs(dummy=None):
        jobs = commands.squeue()
        list_filter.update_data(jobs)

    def cancel_jobs(jobs):
        for job in jobs:
            commands.scancel(job["JOBID"])
        refresh_jobs()

    list_filter.add_handler("w", "Export jobs to file", export)
    list_filter.add_handler("r", "Refresh Jobs", refresh_jobs)
    list_filter.add_handler("c", "Cancel Job", cancel_jobs)

    list_filter.main_loop = main_loop

    main_loop.run()


if __name__ == "__main__":
    main()
