from collective.fingerpointing import _
from zope.interface import Attribute
from zope.interface import Interface
from zope.interface.interfaces import IObjectEvent
from zope.schema import Bool


class IBrowserLayer(Interface):
    """A layer specific for this add-on product."""


class IFingerPointingSettings(Interface):
    """Schema for the control panel form."""

    audit_pas = Bool(
        title=_("Audit Authentication Service?"),
        description=_(
            "Log authentication events like users logging in and logging out, "
            "failed logins, password changes and group membership changes."
        ),
        default=True,
        required=False,
    )

    audit_roles = Bool(
        title=_("Audit Role Assignments?"),
        description=_(
            "Log changes to the global roles of users and groups, "
            "and to local roles on content (sharing)."
        ),
        default=True,
        required=False,
    )

    audit_lifecycle = Bool(
        title=_("Audit Content Type Life Cycle?"),
        description=_(
            "Log content type life cycle events like object creation, modification and removal."
        ),  # noqa: E501
        default=True,
        required=False,
    )

    audit_workflow = Bool(
        title=_("Audit Workflow Transitions?"),
        description=_("Log workflow transitions like object publishing."),
        default=True,
        required=False,
    )

    audit_profile_imports = Bool(
        title=_("Audit Profile Imports?"),
        description=_(
            "Log Generic Setup profile imports; "
            "this is useful to audit add-on installs/uninstalls.",
        ),
        default=True,
        required=False,
    )

    audit_registry = Bool(
        title=_("Audit Registry?"),
        description=_("Log registry events like records being modified."),
        default=True,
        required=False,
    )

    audit_iterate = Bool(
        title=_("Audit Iterate?"),
        description=_(
            "If plone.app.iterate is installed, "
            "log events like content editing checkouts and checkins."
        ),
        default=True,
        required=False,
    )

    site_administrators_see_personal_data = Bool(
        title=_("Allow Site Administrators to see IP addresses and user names?"),
        description=_(
            "In the audit log view, Site Administrators see user names hidden "
            "and IP addresses shortened, because they are personal data. "
            "Switch this on if your Site Administrators need them in full."
        ),
        default=False,
        required=False,
    )


class IPasswordResetRequestedEvent(Interface):
    """A password reset was requested for a user, and a link to reset the
    password was made, for instance to be mailed.

    Plone does not notify this itself; it is fired by this package.
    """

    principal_id = Attribute("Id of the user")


class IPrincipalRolesModifiedEvent(Interface):
    """The global roles of a user or group have been changed.

    PAS does not notify this itself; it is fired by this package.
    """

    principal_id = Attribute("Id of the user or group")
    old_roles = Attribute("Roles before the change")
    new_roles = Attribute("Roles after the change")


class ILocalRolesModifiedEvent(IObjectEvent):
    """The local roles of a user or group on an object have been changed.

    Fired by this package for changes made through the sharing view,
    both in Classic UI and through the ``@sharing`` REST API endpoint;
    unlike ``LocalrolesModifiedEvent`` of plone.app.workflow, it tells what
    has changed.
    """

    principal_id = Attribute("Id of the user or group")
    old_roles = Attribute("Local roles before the change")
    new_roles = Attribute("Local roles after the change")


class ILocalRolesInheritanceModifiedEvent(IObjectEvent):
    """Inheritance of local roles has been switched on or off for an object."""

    inherit = Attribute("True if local roles are inherited from the parent")
