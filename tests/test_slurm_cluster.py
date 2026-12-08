import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from plumbum import local

from lazyslurm import main
from lazyslurm.slurm import commands


class FakeCommand:
    def __init__(self, output="", error=None):
        self.output = output
        self.error = error
        self.calls = []

    def __getitem__(self, args):
        self.calls.append(args if isinstance(args, tuple) else (args,))

        def run():
            if self.error:
                raise self.error
            return self.output

        return run


class SlurmClusterTests(unittest.TestCase):
    def setUp(self):
        self.executor = Mock()
        self.executor.cmd.squeue = FakeCommand("JOBID\n123\n")
        self.executor.cmd.sinfo = FakeCommand("PARTITION NODES STATE\np 1 idle\n")
        self.executor.cmd.scancel = FakeCommand()
        self.executor.cmd.sacct = FakeCommand("JobID State\n---------\n123 COMPLETED\n")
        self.executor_patch = patch.object(commands, "command_executor", self.executor)
        self.executor_patch.start()
        self.addCleanup(self.executor_patch.stop)

    def test_commands_forward_cluster_and_preserve_defaults(self):
        for cluster in (None, "reservatorio"):
            with self.subTest(cluster=cluster), contextlib.redirect_stdout(io.StringIO()):
                suffix = ("--clusters", cluster) if cluster else ()
                commands.squeue(cluster=cluster)
                commands.sinfo(cluster=cluster)
                self.assertTrue(commands.scancel("123", cluster=cluster))
                commands.sacct("123", cluster=cluster)
                self.assertEqual(self.executor.cmd.squeue.calls[-1],
                                 (commands.SQUEUE_FORMAT, "--me") + suffix)
                self.assertEqual(self.executor.cmd.sinfo.calls[-1],
                                 (commands.SINFO_FORMAT,) + suffix)
                self.assertEqual(self.executor.cmd.scancel.calls[-1], ("123",) + suffix)
                self.assertEqual(self.executor.cmd.sacct.calls[-1],
                                 ("-X", "--jobs", "123",
                                  "--format=JobID,State,Elapsed,ExitCode") + suffix)

    def test_squeue_preserves_user_filter_option(self):
        commands.squeue(me=False, cluster="reservatorio")
        self.assertEqual(self.executor.cmd.squeue.calls[-1],
                         (commands.SQUEUE_FORMAT, "", "--clusters", "reservatorio"))

    def test_selected_cluster_banner_is_not_parsed_as_data(self):
        self.executor.cmd.squeue.output = (
            "CLUSTER: reservatorio\n"
            "JOBID PARTITION NAME USER ST TIME\n"
            "123 batch example user R 1:00\n"
        )
        self.executor.cmd.sinfo.output = (
            "CLUSTER: reservatorio\n"
            "PARTITION NODES STATE\n"
            "batch* 25 drng@\n"
            "batch* 3 idle\n"
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            jobs = commands.squeue(cluster="reservatorio")
            partitions = commands.sinfo(cluster="reservatorio")
        self.assertEqual(jobs, [{
            "JOBID": "123", "PARTITION": "batch", "NAME": "example",
            "USER": "user", "ST": "R", "TIME": "1:00",
        }])
        self.assertEqual(partitions, [{
            "PARTITION": "batch", "drng@": "25", "idle": 3, "total": 28,
        }])
        self.assertEqual(output.getvalue(), "")

    def test_cluster_banner_with_no_jobs(self):
        self.executor.cmd.squeue.output = "CLUSTER: reservatorio\nJOBID PARTITION\n"
        self.assertEqual(commands.squeue(cluster="reservatorio"), [])

    def test_errors_do_not_retry_without_cluster(self):
        self.executor.cmd.squeue.error = RuntimeError("cluster unavailable")
        with self.assertRaisesRegex(RuntimeError, "cluster unavailable"):
            commands.squeue(cluster="reservatorio")
        self.assertEqual(len(self.executor.cmd.squeue.calls), 1)

        self.executor.cmd.scancel.error = RuntimeError("cluster unavailable")
        report = Mock()
        self.assertFalse(commands.scancel("123", cluster="reservatorio", on_error=report))
        report.assert_called_once()
        self.assertIn("cluster unavailable", report.call_args.args[0])
        self.assertEqual(self.executor.cmd.scancel.calls,
                         [("123", "--clusters", "reservatorio")])

    def test_plumbum_executes_with_separate_cluster_arguments(self):
        script = (
            "import json, sys\n"
            "with open(sys.argv[1], 'a') as f: "
            "f.write(json.dumps(sys.argv[2:]) + '\\n')\n"
            "print('JOBID\\n123')\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "calls.jsonl")
            executable = local[sys.executable]["-c", script, path]
            executor = SimpleNamespace(cmd=SimpleNamespace(
                squeue=executable, scancel=executable
            ))
            with patch.object(commands, "command_executor", executor):
                commands.squeue(cluster="reservatorio")
                self.assertTrue(commands.scancel("123", cluster="reservatorio"))
            with open(path) as output:
                calls = [json.loads(line) for line in output]
        self.assertEqual(calls, [
            [commands.SQUEUE_FORMAT, "--me", "--clusters", "reservatorio"],
            ["123", "--clusters", "reservatorio"],
        ])


class ClusterCliTests(unittest.TestCase):
    def test_help_works_for_package_and_direct_script_without_ssh(self):
        env = dict(os.environ, LAZYSLURM_REMOTE="invalid-host")
        for command in (
            [sys.executable, "-c", "from lazyslurm.main import main; main()", "--help"],
            [sys.executable, "lazyslurm/main.py", "--help"],
        ):
            with self.subTest(command=command):
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--cluster", result.stdout)
                self.assertIn("-M", result.stdout)

    def test_invalid_cluster_rejected_before_slurm_commands(self):
        for args in (["--cluster", ""], ["--cluster", "a,b"],
                     ["--cluster", "a", "-M", "b"], ["--cluster", "all"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()):
                with patch.object(commands, "squeue") as squeue:
                    with self.assertRaises(SystemExit) as exc:
                        main.main(args)
                    self.assertEqual(exc.exception.code, 2)
                    squeue.assert_not_called()

    def test_short_cluster_option(self):
        with patch.object(commands, "squeue", side_effect=RuntimeError("stop")) as squeue:
            with self.assertRaisesRegex(RuntimeError, "stop"):
                main.main(["-M", "reservatorio"])
            squeue.assert_called_once_with(cluster="reservatorio")

    def test_cluster_reaches_initial_refresh_partition_and_cancel(self):
        job = {"JOBID": "123"}
        list_filter = Mock()
        log_panel = Mock()
        chart = Mock()
        loop = Mock()
        handlers = {}
        alarms = []
        list_filter.add_handler.side_effect = lambda key, desc, callback, **kw: handlers.update(
            {key: callback}
        )
        loop.set_alarm_in.side_effect = lambda seconds, callback, data: alarms.append(
            (callback, data)
        )

        with patch.object(commands, "squeue", return_value=[job]) as squeue, \
             patch.object(commands, "sinfo", return_value=[]) as sinfo, \
             patch.object(commands, "scancel", return_value=True) as scancel, \
             patch.object(main, "ListFilterBox", return_value=list_filter), \
             patch.object(main, "LogPanel", return_value=log_panel), \
             patch.object(main, "PartitionBarChart", return_value=chart), \
             patch.object(main.urwid, "Columns"), patch.object(main.urwid, "Pile"), \
             patch.object(main.urwid, "AttrMap"), \
             patch.object(main.urwid, "connect_signal"), \
             patch.object(main.urwid, "MainLoop", return_value=loop):
            main.main(["--cluster", "reservatorio"])
            alarms[0][0](loop, alarms[0][1])
            handlers["r"]()
            handlers["c"]([job])
            for _ in range(main.AUTO_REFRESH_INTERVAL):
                alarms[1][0](loop, alarms[1][1])

        self.assertEqual(squeue.call_count, 4)
        for call in squeue.call_args_list:
            self.assertEqual(call.kwargs, {"cluster": "reservatorio"})
        sinfo.assert_called_once_with(cluster="reservatorio")
        scancel.assert_called_once_with("123", cluster="reservatorio", on_error=log_panel.log)


if __name__ == "__main__":
    unittest.main()
