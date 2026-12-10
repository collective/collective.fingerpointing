from collective.fingerpointing.interfaces import IFingerPointingSettings
from collective.fingerpointing.logger import log_info
from collective.fingerpointing.utils import audit_enabled
from collective.fingerpointing.utils import get_request_information
from plone.registry.interfaces import IRecordModifiedEvent

SETTINGS_PREFIX = IFingerPointingSettings.__identifier__ + "."


def registry_logger(event):
    """Log registry events like records being modified.

    Changes to our own settings are always logged: otherwise logging could
    be switched off without a trace.

    Only the name of the record is logged, not its value: a value can be a
    password, an API key or personal data. Our own settings are on/off
    switches; their value shows whether logging was started or stopped.
    """
    own_setting = event.record.__name__.startswith(SETTINGS_PREFIX)
    if not own_setting and not audit_enabled("audit_registry"):
        return

    user, ip = get_request_information()

    if IRecordModifiedEvent.providedBy(event):
        action = "modify"
        details = [("object", event.record)]
        if own_setting:
            details.append(("value", event.record.value))
    else:  # should never happen
        action = "-"
        details = [("object", event.record)]

    log_info.audit(user, ip, action, details)
