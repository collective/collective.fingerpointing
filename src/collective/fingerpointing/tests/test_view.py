from collective.fingerpointing.testing import INTEGRATION_TESTING
from plone import api
from plone.app.testing import logout

import unittest


def _fresh_audit_log(*lines):
    """Empty the audit log files, then write these lines."""
    from collective.fingerpointing.config import fingerpointing_config
    from collective.fingerpointing.logger import log_info
    from collective.fingerpointing.utils import audit_log_files

    import os

    for filename in audit_log_files():
        os.remove(filename)
    log_info.configure(fingerpointing_config)
    for line in lines:
        log_info(line)


class LogViewTestCase(unittest.TestCase):

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        self.view = api.content.get_view(
            "fingerpointing-audit-log", self.portal, self.request
        )

    def test_audit_log_view_is_protected(self):
        from AccessControl import Unauthorized

        logout()
        with self.assertRaises(Unauthorized):
            self.portal.restrictedTraverse("@@fingerpointing-audit-log")

    def test_available(self):
        self.assertTrue(self.view.available)

    def test_start_and_size_defaults(self):
        self.assertEqual(self.view.start, 0)
        self.assertEqual(self.view.size, 100)
        self.assertEqual(self.view.query, "")

    def test_start_and_size_from_request(self):
        self.request.form.update({"b_start": "100", "b_size": "50", "query": " foo "})
        self.assertEqual(self.view.start, 100)
        self.assertEqual(self.view.size, 50)
        self.assertEqual(self.view.query, "foo")

    def test_invalid_start_and_size(self):
        self.request.form.update({"b_start": "x", "b_size": "y"})
        self.assertEqual(self.view.start, 0)
        self.assertEqual(self.view.size, 100)
        self.request.form.update({"b_start": "-5", "b_size": "0"})
        self.assertEqual(self.view.start, 0)
        self.assertEqual(self.view.size, 1)
        self.request.form["b_size"] = "1000000"
        self.assertEqual(self.view.size, 1000)

    def _details(self):
        return [event["details"] for event in self.view.batch()]

    def test_batch_newest_first(self):
        _fresh_audit_log("line one", "line two", "line three")
        self.assertEqual(self._details(), ["line three", "line two", "line one"])
        self.assertFalse(self.view.batch().multiple_pages)

    def test_batch_filtered(self):
        _fresh_audit_log("apple", "banana", "apple pie")
        self.request.form["query"] = "apple"
        self.assertEqual(self._details(), ["apple pie", "apple"])
        self.assertEqual(self.view.batch().sequence_length, 2)
        self.request.form["query"] = "cherry"
        self.assertEqual(self._details(), [])
        self.assertIn("No events found.", self.view())

    def test_batch_pages(self):
        _fresh_audit_log("1", "2", "3", "4", "5")
        self.request.form.update({"b_size": "2", "b_start": "2"})
        self.assertEqual(self._details(), ["3", "2"])
        batch = self.view.batch()
        self.assertEqual(batch.sequence_length, 5)
        self.assertEqual(batch.pagenumber, 2)
        self.assertEqual(batch.lastpage, 3)
        self.request.form["b_start"] = "4"
        self.assertEqual(self._details(), ["1"])
        # beyond the last page: show the first
        self.request.form["b_start"] = "10"
        self.assertEqual(self._details(), ["5", "4"])

    def test_render_navigation_above_and_below(self):
        _fresh_audit_log("a1", "a2", "a3")
        self.request.form.update({"b_size": "2", "query": "a"})
        html = self.view()
        self.assertEqual(html.count('<ul class="pagination">'), 2)
        table = html.index('id="audit-log"')
        self.assertLess(html.index('<ul class="pagination">'), table)
        self.assertGreater(html.rindex('<ul class="pagination">'), table)

    def test_render_escapes_values(self):
        _fresh_audit_log("user=- ip=10.0.0.2 action=login failed login=<script>x")
        html = self.view()
        self.assertIn("login=&lt;script&gt;x", html)
        self.assertNotIn("<script>x", html)

    def test_render(self):
        _fresh_audit_log("rendered line")
        html = self.view()
        self.assertIn("Audit Log", html)
        self.assertIn("rendered line", html)
        self.assertIn('name="query"', html)
        self.assertNotIn("audit log view is disabled", html)
        self.assertNotIn("section-byline", html)

    def test_render_without_audit_log_file(self):
        from collective.fingerpointing.logger import log_info

        logfile = log_info.logfile
        log_info.logfile = None
        try:
            self.assertFalse(self.view.available)
            html = self.view()
        finally:
            log_info.logfile = logfile
        self.assertIn("No audit log file specified; audit log view is disabled.", html)
        self.assertNotIn('name="query"', html)


class LogInfoTestCase(unittest.TestCase):

    layer = INTEGRATION_TESTING

    def test_without_log_file(self):
        from collective.fingerpointing.logger import LogInfo
        from logging import INFO
        from testfixtures import LogCapture

        log_info = LogInfo({})
        self.assertFalse(log_info.has_log_file)
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            log_info("not written to a file")
            log.check(("collective.fingerpointing", "INFO", "not written to a file"))
