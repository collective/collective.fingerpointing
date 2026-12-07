from collective.fingerpointing.testing import INTEGRATION_TESTING

import os
import unittest


class UtilsTestCase(unittest.TestCase):

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.request = self.layer["request"]

    def test_get_request_information(self):
        from collective.fingerpointing import utils

        self.assertEqual(utils.get_request_information(), ("test_user_1_", "None"))

    def test_get_request_information_anonymous(self):
        from plone.app.testing import logout

        logout()
        from collective.fingerpointing import utils

        self.assertEqual(utils.get_request_information(), ("-", "None"))

    def test_get_request_information_cloudflare(self):
        self.request.environ["HTTP_CF_CONNECTING_IP"] = "192.168.1.1"
        from collective.fingerpointing import utils

        self.assertEqual(
            utils.get_request_information(), ("test_user_1_", "192.168.1.1")
        )

    def test_get_request_information_forwarded_for(self):
        self.request.environ["HTTP_X_FORWARDED_FOR"] = "10.0.0.1"
        from collective.fingerpointing import utils

        self.assertEqual(utils.get_request_information(), ("test_user_1_", "10.0.0.1"))

    def test_get_request_information_cloudflare_wins(self):
        self.request.environ["HTTP_X_FORWARDED_FOR"] = "10.0.0.1"
        self.request.environ["HTTP_CF_CONNECTING_IP"] = "192.168.1.1"
        from collective.fingerpointing import utils

        self.assertEqual(
            utils.get_request_information(), ("test_user_1_", "192.168.1.1")
        )

    def test_audit_log_files(self):
        from collective.fingerpointing import utils

        audit_log_files = utils.audit_log_files()
        # we have at least one log file to process
        self.assertGreaterEqual(len(audit_log_files), 1)
        # the first file is the current audit log
        self.assertEqual("/audit.log", audit_log_files[0][-10:])


class UtilsOneLargeLogFileTestCase(unittest.TestCase):

    layer = INTEGRATION_TESTING

    def setUp(self):
        # fresh audit log
        from collective.fingerpointing.config import fingerpointing_config
        from collective.fingerpointing.logger import log_info
        from collective.fingerpointing.utils import audit_log_files

        for filename in audit_log_files():
            os.remove(filename)
        log_info.configure(fingerpointing_config)

    def test_audit_log_lines_of(self):
        from collective.fingerpointing.logger import log_info

        # prepare some loglines
        log_info("1")
        log_info("2")
        log_info("3")
        from collective.fingerpointing import utils

        audit_log_files = utils.audit_log_files()
        self.assertEqual(len(audit_log_files), 1)
        lines_gen = utils.audit_log_lines_of(audit_log_files[0])
        self.assertEqual(next(lines_gen)[-1], "3")
        self.assertEqual(next(lines_gen)[-1], "2")
        self.assertEqual(next(lines_gen)[-1], "1")


class UtilsMultipleLogFilesTestCase(unittest.TestCase):

    layer = INTEGRATION_TESTING

    def setUp(self):
        # create more than one logfile
        from collective.fingerpointing.config import fingerpointing_config
        from collective.fingerpointing.logger import log_info
        from collective.fingerpointing.utils import audit_log_files

        for filename in audit_log_files():
            os.remove(filename)
        fingerpointing_config["audit-log-max-size"] = 80
        fingerpointing_config["audit-log-old-files"] = 12
        log_info.configure(fingerpointing_config)

    def tearDown(self):
        from collective.fingerpointing.config import fingerpointing_config
        from collective.fingerpointing.logger import log_info

        del fingerpointing_config["audit-log-max-size"]
        del fingerpointing_config["audit-log-old-files"]
        log_info.configure(fingerpointing_config)

    def test_all_audit_log_lines(self):
        from collective.fingerpointing.logger import log_info

        # prepare some loglines to create 2 files
        log_info("1")
        log_info("2")
        log_info("3")
        log_info("4")
        # check for min 2 files
        from collective.fingerpointing import utils

        audit_log_files = utils.audit_log_files()
        self.assertGreaterEqual(len(audit_log_files), 2)
        # check if we get all entries reversed
        lines_gen = utils.all_audit_log_lines()
        self.assertEqual(next(lines_gen)[-1], "4")
        self.assertEqual(next(lines_gen)[-1], "3")
        self.assertEqual(next(lines_gen)[-1], "2")
        self.assertEqual(next(lines_gen)[-1], "1")

    def test_more_than_ten_backups(self):
        from collective.fingerpointing import utils
        from collective.fingerpointing.logger import log_info

        for i in range(24):
            log_info(f"event {i:02d}")
        # not a backup made by the log rotation
        with open(log_info.logfile + ".2.gz", "wb") as f:
            f.write(b"\x1f\x8b")
        self.addCleanup(os.remove, log_info.logfile + ".2.gz")

        files = [os.path.basename(f) for f in utils.audit_log_files()]
        self.assertEqual(
            files, ["audit.log"] + [f"audit.log.{i}" for i in range(1, 13)]
        )
        events = [int(line[-2:]) for line in utils.all_audit_log_lines()]
        self.assertEqual(len(events), 13)
        self.assertEqual(events, sorted(events, reverse=True))

    def test_old_files_default(self):
        from collective.fingerpointing.config import fingerpointing_config
        from collective.fingerpointing.logger import log_info

        config = dict(fingerpointing_config)
        del config["audit-log-old-files"]
        log_info.configure(config)
        self.assertEqual(log_info.handler.backupCount, 1)

    def test_max_size_with_suffix(self):
        from collective.fingerpointing.config import fingerpointing_config
        from collective.fingerpointing.logger import log_info

        for value, expected in (("10485760", 10485760), ("10MB", 10485760)):
            fingerpointing_config["audit-log-max-size"] = value
            log_info.configure(fingerpointing_config)
            self.assertEqual(log_info.handler.maxBytes, expected)


class ParseAuditLogLineTestCase(unittest.TestCase):

    def parse(self, line):
        from collective.fingerpointing.utils import parse_audit_log_line

        return tuple(parse_audit_log_line(line).values())

    def test_text(self):
        prefix = "2026-10-26 10:24:19,717 - INFO - "
        time = "2026-10-26 10:24:19,717"
        for message, expected in (
            # AUDIT_MESSAGE ends with a space without details,
            # which is stripped when the file is read
            ("user=admin ip=10.0.0.1 action=login", ("admin", "10.0.0.1", "login", "")),
            (
                "user=J Doe ip=10.0.0.1, 10.0.0.2 action=local roles change "
                "object=<Folder at /plone/a b> roles=Editor,Reader old_roles=",
                (
                    "J Doe",
                    "10.0.0.1, 10.0.0.2",
                    "local roles change",
                    "object=<Folder at /plone/a b> roles=Editor,Reader old_roles=",
                ),
            ),
            ("just a message", ("", "", "", "just a message")),
        ):
            self.assertEqual(self.parse(prefix + message), (time, "INFO") + expected)

    def test_json(self):
        self.assertEqual(
            self.parse(
                '{"timestamp": "2026-10-26T09:25:02.108Z", "level": "INFO", '
                '"action": "local roles change", "user": "admin", "ip": "10.0.0.1", '
                '"details": {"object": {"path": "/plone/news", "uid": "6f1c"}, '
                '"roles": ["Editor", "Reader"], "inherit": true}}'
            ),
            (
                "2026-10-26T09:25:02.108Z",
                "INFO",
                "admin",
                "10.0.0.1",
                "local roles change",
                "object=/plone/news roles=Editor,Reader inherit=True",
            ),
        )
        self.assertEqual(
            self.parse('{"timestamp": "x", "level": "INFO", "message": "hello"}'),
            ("x", "INFO", "", "", "", "hello"),
        )

    def test_other_lines(self):
        for line in ("", "second line of an old event", "{broken"):
            self.assertEqual(self.parse(line), ("", "", "", "", "", line))
