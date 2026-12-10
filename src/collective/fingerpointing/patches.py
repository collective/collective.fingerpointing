"""Fire events for role changes, which Plone does not notify itself.

- Global roles: every change made through the Users and Groups control panel,
  the ``@users``/``@groups`` REST API endpoints or ``portal_groups`` ends up in
  the role manager plugin of PlonePAS. Since Products.PluggableAuthService 4.3
  its ``assignRoleToPrincipal`` and ``removeRoleFromPrincipal`` fire events of
  their own, which ``pas_role_event_handler`` translates; PlonePAS sets all
  roles of a principal at once in ``assignRolesToPrincipal``, without them.
- Local roles: the Classic UI sharing view and the ``@sharing`` REST API
  endpoint both use the methods of the sharing view. Both fire
  ``LocalrolesModifiedEvent`` afterwards, but that does not tell what has
  changed.

Also fire an event for password reset requests: the Classic UI form, the
``@users`` REST API endpoint and the mail to new users all ask
``portal_password_reset`` for a reset link, which notifies nothing.
"""

from collective.fingerpointing.events import (  # noqa: E501
    LocalRolesInheritanceModifiedEvent,
)
from collective.fingerpointing.events import LocalRolesModifiedEvent
from collective.fingerpointing.events import PasswordResetRequestedEvent
from collective.fingerpointing.events import PrincipalRolesModifiedEvent
from contextlib import contextmanager
from functools import wraps
from plone import api
from plone.api.exc import CannotGetPortalError
from zope.event import notify

import logging

try:
    from Products.PluggableAuthService.interfaces.events import (  # noqa: E501
        IRoleAssignedToPrincipalEvent,
    )
    from Products.PluggableAuthService.interfaces.events import (  # noqa: E501
        IRoleRemovedFromPrincipalEvent,
    )
except ImportError:  # Products.PluggableAuthService < 4.3
    IRoleAssignedToPrincipalEvent = IRoleRemovedFromPrincipalEvent = None


logger = logging.getLogger("fingerpointing common")

PATCHED = "_fingerpointing_patched"


# every principal has these; plone.api stores them anyway
VIRTUAL_ROLES = frozenset(["Anonymous", "Authenticated"])


def global_roles(plugin, principal_id):
    roles = plugin._principal_roles.get(principal_id, ())
    return tuple(sorted(set(roles) - VIRTUAL_ROLES))


@contextmanager
def global_roles_change(plugin, principal_id):
    old_roles = global_roles(plugin, principal_id)
    yield
    new_roles = global_roles(plugin, principal_id)
    if old_roles != new_roles:
        notify(PrincipalRolesModifiedEvent(principal_id, old_roles, new_roles))


def local_roles(context):
    return {
        principal_id: tuple(sorted(roles))
        for principal_id, roles in context.get_local_roles()
    }


@contextmanager
def local_roles_change(context):
    old = local_roles(context)
    yield
    new = local_roles(context)
    for principal_id in sorted(set(old) | set(new)):
        old_roles = old.get(principal_id, ())
        new_roles = new.get(principal_id, ())
        if old_roles != new_roles:
            notify(LocalRolesModifiedEvent(context, principal_id, old_roles, new_roles))


def site_role_manager():
    try:
        acl_users = api.portal.get_tool("acl_users")
    except CannotGetPortalError:
        return None
    return getattr(acl_users, "portal_role_manager", None)


def pas_role_event_handler(event):
    """Fire PrincipalRolesModifiedEvent, with the roles before and after,
    for the role events of Products.PluggableAuthService 4.3 and later.
    """
    if IRoleAssignedToPrincipalEvent is None:
        return
    assigned = IRoleAssignedToPrincipalEvent.providedBy(event)
    if not assigned and not IRoleRemovedFromPrincipalEvent.providedBy(event):
        return
    role = event.role_id
    if role in VIRTUAL_ROLES:
        return
    plugin = site_role_manager()
    # the event is fired after the change
    new_roles = global_roles(plugin, event.principal) if plugin is not None else ()
    if (role in new_roles) != assigned:
        # fired by another role manager than the one of the site:
        # only report the change itself
        new_roles = (role,) if assigned else ()
    if assigned:
        old_roles = tuple(sorted(set(new_roles) - {role}))
    else:
        old_roles = tuple(sorted(set(new_roles) | {role}))
    notify(PrincipalRolesModifiedEvent(event.principal, old_roles, new_roles))


def patch_role_manager():
    from Products.PlonePAS.plugins.role import GroupAwareRoleManager

    if getattr(GroupAwareRoleManager, PATCHED, False):
        return

    original_assign_roles = GroupAwareRoleManager.assignRolesToPrincipal

    # this one is wrapped by AccessControl's postonly, which needs REQUEST
    @wraps(original_assign_roles)
    def assignRolesToPrincipal(self, roles, principal_id, REQUEST=None):
        with global_roles_change(self, principal_id):
            return original_assign_roles(self, roles, principal_id, REQUEST)

    GroupAwareRoleManager.assignRolesToPrincipal = assignRolesToPrincipal

    if IRoleAssignedToPrincipalEvent is None:
        # BBB: Products.PluggableAuthService < 4.3 fires no role events
        logger.warning(
            "Products.PluggableAuthService < 4.3 fires no role events, so "
            "the role manager is patched instead. Pin "
            "Products.PluggableAuthService to 4.3 or newer."
        )
        original_assign_role = GroupAwareRoleManager.assignRoleToPrincipal
        original_remove_role = GroupAwareRoleManager.removeRoleFromPrincipal

        @wraps(original_assign_role)
        def assignRoleToPrincipal(self, role_id, principal_id, REQUEST=None):
            with global_roles_change(self, principal_id):
                return original_assign_role(
                    self, role_id, principal_id, REQUEST=REQUEST
                )

        @wraps(original_remove_role)
        def removeRoleFromPrincipal(self, role_id, principal_id):
            with global_roles_change(self, principal_id):
                return original_remove_role(self, role_id, principal_id)

        GroupAwareRoleManager.assignRoleToPrincipal = assignRoleToPrincipal
        GroupAwareRoleManager.removeRoleFromPrincipal = removeRoleFromPrincipal

    setattr(GroupAwareRoleManager, PATCHED, True)


def patch_sharing_view():
    from plone.app.workflow.browser.sharing import SharingView

    if getattr(SharingView, PATCHED, False):
        return

    original_update_role_settings = SharingView.update_role_settings
    original_update_inherit = SharingView.update_inherit

    @wraps(original_update_role_settings)
    def update_role_settings(self, new_settings, reindex=True):
        with local_roles_change(self.context):
            return original_update_role_settings(self, new_settings, reindex=reindex)

    # blocking inheritance can also set local roles, to keep access
    @wraps(original_update_inherit)
    def update_inherit(self, status=True, reindex=True):
        with local_roles_change(self.context):
            changed = original_update_inherit(self, status=status, reindex=reindex)
        if changed:
            notify(LocalRolesInheritanceModifiedEvent(self.context, bool(status)))
        return changed

    SharingView.update_role_settings = update_role_settings
    SharingView.update_inherit = update_inherit
    setattr(SharingView, PATCHED, True)


def patch_password_reset_tool():
    from Products.CMFPlone.PasswordResetTool import PasswordResetTool

    if getattr(PasswordResetTool, PATCHED, False):
        return

    original_request_reset = PasswordResetTool.requestReset

    @wraps(original_request_reset)
    def requestReset(self, userid):
        reset = original_request_reset(self, userid)
        if reset is not None:  # None: no such user
            notify(PasswordResetRequestedEvent(userid))
        return reset

    PasswordResetTool.requestReset = requestReset
    setattr(PasswordResetTool, PATCHED, True)


def apply():
    patch_role_manager()
    patch_sharing_view()
    patch_password_reset_tool()
    logger.debug(
        "Patched role manager, sharing view and password reset tool "
        "to audit role changes and password reset requests"
    )
