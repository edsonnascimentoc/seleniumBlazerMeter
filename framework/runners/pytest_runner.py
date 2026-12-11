"""
Corrected Taurus PyTest runner based on Taurus 1.17.1.

Changes:
- A teardown failure upgrades an existing sample to BROKEN.
- The first non-zero pytest exit code is retained across iterations.
- The process entry point propagates the aggregate exit code to Taurus.
"""
import json
import os.path
import sys
import time
from optparse import OptionParser, BadOptionError, AmbiguousOptionError

import pytest
import apiritif
from apiritif.samples import Sample, ApiritifSampleExtractor


class RecordingPlugin(object):
    def __init__(self, report_path):
        self._report_path = report_path
        self._report_fds = None
        self.test_count = 0
        self.failed_tests = 0
        self.passed_tests = 0
        self._sample = None
        self.start_time = None
        self.end_time = None
        self.apiritif_extractor = ApiritifSampleExtractor()

    def prepare(self):
        if self._report_fds is None:
            self._report_fds = open(self._report_path, 'w')

    def post_process(self):
        if self._report_fds is not None:
            self._report_fds.close()
            self._report_fds = None

    def _write_sample(self, sample):
        if self._report_fds is None:
            raise ValueError("Plugin wasn't prepared")
        self._report_fds.write("%s\n" % json.dumps(sample.to_dict()))
        self._report_fds.flush()

    def _write_stdout_report(self, label):
        report_pattern = "%s,Total:%d Passed:%d Failed:%d\n"
        sys.stdout.write(report_pattern % (
            label, self.test_count, self.passed_tests, self.failed_tests
        ))
        sys.stdout.flush()

    @staticmethod
    def _error_message(report):
        longrepr = getattr(report, "longrepr", None)
        reprcrash = getattr(longrepr, "reprcrash", None)
        message = getattr(reprcrash, "message", None)
        if message:
            return str(message)
        if longrepr:
            return str(longrepr)
        return "Pytest reported a test or teardown failure"

    def _fill_sample(self, report, status):
        filename, lineno, test_case = report.location
        test_suite = os.path.splitext(os.path.basename(filename))[0]
        start_time = time.time() - report.duration

        if self._sample is None:
            self._sample = Sample(
                test_suite=test_suite,
                test_case=test_case,
                status=status,
                duration=report.duration,
                start_time=start_time
            )
            self._sample.extras = {"filename": filename}
        elif status == "BROKEN":
            # Setup/teardown errors must override a prior PASSED/FAILED/SKIPPED.
            self._sample.status = "BROKEN"
        elif status == "FAILED" and self._sample.status not in ("BROKEN",):
            self._sample.status = "FAILED"

        if status in ("FAILED", "BROKEN"):
            self._sample.error_msg = self._error_message(report)

    def _report_sample(self, label):
        if self._sample is None:
            return

        if self._sample.status == "PASSED":
            self.passed_tests += 1
        elif self._sample.status in ("BROKEN", "FAILED"):
            self.failed_tests += 1

        samples_processed = self._process_apiritif_samples(self._sample, label)
        if not samples_processed:
            self._process_sample(self._sample, label)
        self._sample = None

    def _process_sample(self, sample, label):
        self._write_sample(sample)
        self._write_stdout_report(label)

    def _process_apiritif_samples(self, sample, label):
        samples_processed = 0
        recording = apiritif.recorder.pop_events(
            from_ts=self.start_time, to_ts=self.end_time
        )
        if not recording:
            return samples_processed

        try:
            samples = self.apiritif_extractor.parse_recording(recording, sample)
        except BaseException as exc:
            print("Warning: Couldn't parse recording: %s" % exc)
            samples = []

        for recorded_sample in samples:
            samples_processed += 1
            self._process_sample(recorded_sample, label)
        return samples_processed

    def pytest_runtest_logreport(self, report):
        _, _, test_name = report.location

        if report.when == "call":
            if report.passed:
                self._fill_sample(report, "PASSED")
            elif report.failed:
                self._fill_sample(report, "FAILED")
            elif report.skipped:
                self._fill_sample(report, "SKIPPED")

        elif report.when == "setup":
            self.test_count += 1
            self.start_time = time.time()
            if report.failed:
                self._fill_sample(report, "BROKEN")
            elif report.skipped:
                self._fill_sample(report, "SKIPPED")

        elif report.when == "teardown":
            if not report.passed:
                self._fill_sample(report, "BROKEN")
            self.end_time = time.time()
            self._report_sample(test_name)


def run_pytest(argv, report_path, iteration_limit, duration_limit, numprocesses):
    plugin = RecordingPlugin(report_path)
    plugin.prepare()
    start_time = int(time.time())
    iteration = 0
    aggregate_exit_code = int(pytest.ExitCode.OK)

    try:
        while True:
            retcode = int(pytest.main(["-s"] + argv, plugins=[plugin]))
            iteration += 1

            # Keep the first non-zero result. A later passing iteration must
            # never erase a failure from an earlier iteration.
            if retcode != int(pytest.ExitCode.OK) and aggregate_exit_code == 0:
                aggregate_exit_code = retcode

            # Preserve the existing Taurus loop semantics for test failures
            # (ExitCode 1), but stop on interruption and runner/usage errors.
            if retcode in (
                int(pytest.ExitCode.INTERRUPTED),
                int(pytest.ExitCode.INTERNAL_ERROR),
                int(pytest.ExitCode.USAGE_ERROR),
                int(pytest.ExitCode.NO_TESTS_COLLECTED),
            ):
                break

            if 0 < duration_limit < int(time.time()) - start_time:
                break
            if iteration >= iteration_limit:
                break

    finally:
        plugin.post_process()
        if plugin.test_count == 0:
            raise ValueError("Nothing to test. No tests were found.")

    return aggregate_exit_code


class SkippingUnknownOptionParser(OptionParser):
    """Pass unknown options through to pytest."""
    def _process_args(self, largs, rargs, values):
        while rargs:
            try:
                OptionParser._process_args(self, largs, rargs, values)
            except (BadOptionError, AmbiguousOptionError) as exc:
                largs.append(exc.opt_str)


if __name__ == "__main__":
    parser = SkippingUnknownOptionParser()
    parser.add_option("-r", "--report-file", action="store", default="report.ldjson")
    parser.add_option("-i", "--iterations", action="store", default=0)
    parser.add_option("-d", "--duration", action="store", default=0)
    parser.add_option("-n", "--numprocesses", action="store", default=0)
    opts, args = parser.parse_args()

    opts.iterations = int(opts.iterations)
    opts.duration = float(opts.duration)
    if opts.numprocesses:
        args.extend(["-n", opts.numprocesses])
        args.extend(["--dist", "loadscope"])

    if opts.iterations == 0:
        opts.iterations = sys.maxsize if opts.duration > 0 else 1

    exit_code = run_pytest(
        args, opts.report_file, int(opts.iterations),
        float(opts.duration), str(opts.numprocesses)
    )
    sys.exit(exit_code)
