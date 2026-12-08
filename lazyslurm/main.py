import argparse

import urwid

if __package__:
    from .ui.palettes import NORD_PALETTE
    from .ui.widgets import ListFilterBox, LogPanel, PartitionBarChart
else:
    from ui.palettes import NORD_PALETTE
    from ui.widgets import ListFilterBox, LogPanel, PartitionBarChart


def unhandled(key):
    if key in ("q", "Q"):
        raise urwid.ExitMainLoop()


AUTO_REFRESH_INTERVAL = 10  # seconds


def main(argv=None):
    parser = argparse.ArgumentParser(description="Monitor and manage Slurm jobs.")
    parser.add_argument(
        "-M", "--cluster",
        action="append",
        metavar="NAME",
        help="Operate on a single Slurm cluster instead of the default cluster.",
    )
    args = parser.parse_args(argv)
    if args.cluster and (
        len(args.cluster) != 1
        or not args.cluster[0].strip()
        or any(c.isspace() or c == "," for c in args.cluster[0])
        or args.cluster[0].lower() == "all"
    ):
        parser.error("--cluster requires exactly one cluster name")
    cluster = args.cluster[0] if args.cluster else None

    if __package__:
        from .slurm import commands
    else:
        from slurm import commands

    def export(jobs):
        with open("jobs.txt", "w") as o:
            for job in jobs:
                o.write(f"{job}\n")
        list_filter.open_pop_up(
            pop_up_type=ListFilterBox.MESSAGE_POPUP, message="Jobs exported succesfully"
        )

    jobs = commands.squeue(cluster=cluster)
    list_filter = ListFilterBox(jobs, title="JOBS")

    countdown_state = {"remaining": AUTO_REFRESH_INTERVAL}

    def update_partition_panel(loop, partition_chart):
        sinfo = commands.sinfo(cluster=cluster)
        sinfo.sort(key=lambda x: x["total"], reverse=True)
        partition_chart.update(sinfo)
        loop.set_alarm_in(5, update_partition_panel, partition_chart)

    log_panel = LogPanel()
    partition_chart = PartitionBarChart()
    columns = urwid.Columns(
        [
            ("weight", 2, log_panel),
            ("weight", 1, partition_chart),
        ]
    )

    pile = urwid.Pile([list_filter, (10, columns)])

    main_loop = urwid.MainLoop(
        urwid.AttrMap(pile, "background"),
        palette=NORD_PALETTE,
        unhandled_input=unhandled,
        pop_ups=True,
    )

    def refresh_jobs(dummy=None):
        jobs = commands.squeue(cluster=cluster)
        list_filter.update_data(jobs)

    def cancel_jobs(jobs):
        for job in jobs:
            commands.scancel(job["JOBID"], cluster=cluster, on_error=log_panel.log)
        refresh_jobs()

    urwid.connect_signal(list_filter, "log", log_panel.log)

    list_filter.add_handler("w", "Export jobs to file", export)
    list_filter.add_handler("r", "Refresh Jobs", refresh_jobs)
    list_filter.add_handler("c", "Cancel Job", cancel_jobs, confirmation=True)

    def countdown_tick(loop, data):
        countdown_state["remaining"] -= 1
        if countdown_state["remaining"] <= 0:
            refresh_jobs()
            countdown_state["remaining"] = AUTO_REFRESH_INTERVAL
        list_filter.update_countdown(countdown_state["remaining"])
        loop.set_alarm_in(1, countdown_tick, None)

    main_loop.set_alarm_in(1, update_partition_panel, partition_chart)
    main_loop.set_alarm_in(1, countdown_tick, None)

    main_loop.run()


if __name__ == "__main__":
    main()
