from plone import api

import logging

logger = logging.getLogger(__name__)

SETUP = "collective.fingerpointing: Setup"


def remove_setup_from_site_administrator(setup_tool):
    """Take the Setup permission away from Site Administrator.

    A Site Administrator could switch off the auditing of their own actions.
    Other roles that a site gave the permission to keep it.
    """
    portal = api.portal.get()
    roles = [r["name"] for r in portal.rolesOfPermission(SETUP) if r["selected"]]
    if "Site Administrator" not in roles:
        return
    roles.remove("Site Administrator")
    acquire = bool(portal.acquiredRolesAreUsedBy(SETUP))
    portal.manage_permission(SETUP, roles, acquire=acquire)
    logger.info("Removed %r from Site Administrator.", SETUP)
