from collective.fingerpointing.logger import log_info
from collective.fingerpointing.utils import all_audit_log_lines
from collective.fingerpointing.utils import count_audit_log_lines
from collective.fingerpointing.utils import parse_audit_log_line
from itertools import islice
from plone.base.batch import Batch
from Products.Five.browser import BrowserView

DEFAULT_SIZE = 100
SIZES = (50, 100, 200, 500, 1000)


class AuditLogPage(list):
    """The events on one page; tells Batch how many there are in total."""

    actual_result_count = 0


class LogView(BrowserView):
    sizes = SIZES

    @property
    def available(self):
        return log_info.has_log_file

    def _number(self, name, default, minimum):
        try:
            return max(int(self.request.form.get(name, default)), minimum)
        except ValueError:
            return default

    @property
    def start(self):
        return self._number("b_start", 0, minimum=0)

    @property
    def size(self):
        return min(self._number("b_size", DEFAULT_SIZE, minimum=1), max(SIZES))

    @property
    def query(self):
        return self.request.form.get("query", "").strip()

    def batch(self):
        """Return the requested page of events, newest first.

        Only the lines on that page are parsed.
        """
        query = self.query
        total = count_audit_log_lines(query)
        start = self.start if self.start < total else 0
        lines = (line for line in all_audit_log_lines() if query in line)
        events = AuditLogPage(
            parse_audit_log_line(line)
            for line in islice(lines, start, start + self.size)
        )
        events.actual_result_count = total
        return Batch(events, self.size, start)

    @property
    def base_url(self):
        return self.context.absolute_url() + "/@@fingerpointing-audit-log"
