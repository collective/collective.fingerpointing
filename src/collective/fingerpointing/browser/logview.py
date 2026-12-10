from collective.fingerpointing.interfaces import IFingerPointingSettings
from collective.fingerpointing.logger import log_info
from collective.fingerpointing.utils import all_audit_log_lines
from collective.fingerpointing.utils import count_audit_log_lines
from collective.fingerpointing.utils import event_text
from collective.fingerpointing.utils import parse_audit_log_line
from functools import cached_property
from itertools import islice
from plone import api
from plone.base.batch import Batch
from Products.Five.browser import BrowserView

DEFAULT_SIZE = 100
PERSONAL_DATA = "collective.fingerpointing: View Personal Data"
SITE_ADMINISTRATORS_SETTING = (
    IFingerPointingSettings.__identifier__ + ".site_administrators_see_personal_data"
)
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

    @cached_property
    def anonymize(self):
        """Hide user names and shorten IP addresses, unless the user has the
        permission to view personal data, or is a Site Administrator and the
        settings allow Site Administrators to see them."""
        if api.user.has_permission(PERSONAL_DATA, obj=self.context):
            return False
        allowed = api.portal.get_registry_record(
            SITE_ADMINISTRATORS_SETTING, default=False
        )
        return not (
            allowed and "Site Administrator" in api.user.get_roles(obj=self.context)
        )

    def batch(self):
        """Return the requested page of events, newest first.

        Only the lines on that page are parsed, unless the events are
        anonymized and filtered: then the search must not find the hidden
        values, so every line is parsed and searched as it is shown.
        """
        query = self.query
        if self.anonymize and query:
            return self._anonymized_batch(query)
        total = count_audit_log_lines(query)
        start = self.start if self.start < total else 0
        lines = (line for line in all_audit_log_lines() if query in line)
        events = AuditLogPage(
            parse_audit_log_line(line, anonymize=self.anonymize)
            for line in islice(lines, start, start + self.size)
        )
        events.actual_result_count = total
        return Batch(events, self.size, start)

    def _anonymized_batch(self, query):
        start = self.start
        page = self._anonymized_page(query, start)
        if start and start >= page.actual_result_count:
            start = 0  # like batch(): show the first page instead
            page = self._anonymized_page(query, start)
        return Batch(page, self.size, start)

    def _anonymized_page(self, query, start):
        """Return the matching events from start on, keeping only one page."""
        page = AuditLogPage()
        for line in all_audit_log_lines():
            event = parse_audit_log_line(line, anonymize=True)
            if query not in event_text(event):
                continue
            if start <= page.actual_result_count < start + self.size:
                page.append(event)
            page.actual_result_count += 1
        return page

    @property
    def base_url(self):
        return self.context.absolute_url() + "/@@fingerpointing-audit-log"
