from Acquisition import aq_base
from collective.fingerpointing.logger import AuditObject
from collective.fingerpointing.logger import log_info
from collective.fingerpointing.utils import audit_enabled
from collective.fingerpointing.utils import get_request_information
from zope.lifecycleevent import IObjectAddedEvent
from zope.lifecycleevent import IObjectModifiedEvent
from zope.lifecycleevent import IObjectMovedEvent
from zope.lifecycleevent import IObjectRemovedEvent


def lifecycle_logger(obj, event):
    """Log content type life cycle events like object creation,
    modification, removal, move and rename.
    """
    if not audit_enabled("audit_lifecycle"):
        return

    details = [("object", AuditObject(obj))]

    if IObjectAddedEvent.providedBy(event):
        action = "create"
    elif IObjectModifiedEvent.providedBy(event):
        action = "modify"
    elif IObjectRemovedEvent.providedBy(event):
        action = "remove"
    elif IObjectMovedEvent.providedBy(event):
        if aq_base(obj) is not aq_base(event.object):
            # the event is also dispatched to the contents of a moved folder
            return
        same_parent = aq_base(event.oldParent) is aq_base(event.newParent)
        action = "rename" if same_parent else "move"
        old_path = event.oldParent.getPhysicalPath() + (event.oldName,)
        details.append(("old_path", "/".join(old_path)))
    else:  # should never happen
        action = "-"

    user, ip = get_request_information()
    log_info.audit(user, ip, action, details)
