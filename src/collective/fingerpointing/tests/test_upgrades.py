from collective.fingerpointing.testing import INTEGRATION_TESTING
from plone import api

import unittest


class BaseUpgradeTestCase(unittest.TestCase):

    layer = INTEGRATION_TESTING
    profile_id = "collective.fingerpointing:default"

    def setUp(self):
        self.portal = self.layer["portal"]
        self.setup = self.portal["portal_setup"]
        self.setup.setLastVersionForProfile(self.profile_id, self.from_)

    def _get_upgrade_step_by_title(self, title):
        """Return the upgrade step that matches the title specified."""
        self.setup.setLastVersionForProfile(self.profile_id, self.from_)
        upgrades = self.setup.listUpgrades(self.profile_id)
        steps = [s for s in upgrades[0] if s["title"] == title]
        return steps[0] if steps else None

    def _do_upgrade(self, step):
        """Execute an upgrade step."""
        request = self.layer["request"]
        request.form["profile_id"] = self.profile_id
        request.form["upgrades"] = [step["id"]]
        self.setup.manage_doUpgrades(request=request)


class To2TestCase(BaseUpgradeTestCase):

    from_ = "1"
    to_ = "2"

    def test_profile_version(self):
        version = self.setup.getLastVersionForProfile(self.profile_id)[0]
        self.assertEqual(version, self.from_)

    def test_registered_steps(self):
        steps = len(self.setup.listUpgrades(self.profile_id)[0])
        self.assertEqual(steps, 2)

    def test_update_configlet(self):
        # check if the upgrade step is registered
        title = "Update control panel configlet"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        # simulate state on previous version
        cptool = api.portal.get_tool("portal_controlpanel")
        configlet = cptool.getActionObject("Products/fingerpointing")
        configlet.permissions = old_permissions = ("cmf.ManagePortal",)
        self.assertEqual(configlet.getPermissions(), old_permissions)

        # run the upgrade step to validate the update
        self._do_upgrade(step)
        configlet = cptool.getActionObject("Products/fingerpointing")
        new_permissions = ("collective.fingerpointing: Setup",)
        self.assertEqual(configlet.getPermissions(), new_permissions)

    def test_update_user_actions(self):
        # check if the upgrade step is registered
        title = "Update user actions"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        # simulate state on previous version
        permission = "collective.fingerpointing: View Audit Log"
        self.portal.manage_permission(permission_to_manage=permission, roles=[])
        roles = self.portal.rolesOfPermission(permission)
        roles = [r["name"] for r in roles if r["selected"]]
        self.assertListEqual(roles, [])

        user_actions = self.portal["portal_actions"].user
        del user_actions["audit-log"]
        self.assertNotIn("audit-log", user_actions)

        # run the upgrade step to validate the update
        self._do_upgrade(step)
        roles = self.portal.rolesOfPermission(permission)
        roles = [
            r["name"] for r in roles if r["selected"]
        ]  # noqa: E501; pylint: disable=W1662
        self.assertListEqual(roles, ["Manager", "Site Administrator"])

        permissions = user_actions["audit-log"].permissions
        expected = (permission,)
        self.assertEqual(permissions, expected)
        url_expr = user_actions["audit-log"].url_expr
        self.assertIn("/@@fingerpointing-audit-log", url_expr)


class To3TestCase(BaseUpgradeTestCase):

    from_ = "2"
    to_ = "3"

    def test_profile_version(self):
        version = self.setup.getLastVersionForProfile(self.profile_id)[0]
        self.assertEqual(version, self.from_)

    def test_registered_steps(self):
        steps = len(self.setup.listUpgrades(self.profile_id)[0])
        self.assertEqual(steps, 1)

    def test_update_user_actions(self):
        # check if the upgrade step is registered
        title = "Update user actions"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        # simulate state on previous version
        user_actions = self.portal["portal_actions"].user
        user_actions.moveObjectsDown("audit-log")
        self.assertEqual(list(user_actions.keys())[-1], "audit-log")
        self.assertEqual(list(user_actions.keys())[-2], "logout")

        # run the upgrade step to validate the update
        self._do_upgrade(step)
        self.assertEqual(list(user_actions.keys())[-1], "logout")
        self.assertEqual(list(user_actions.keys())[-2], "audit-log")


class To4TestCase(BaseUpgradeTestCase):

    from_ = "3"
    to_ = "4"

    def test_profile_version(self):
        version = self.setup.getLastVersionForProfile(self.profile_id)[0]
        self.assertEqual(version, self.from_)

    def test_registered_steps(self):
        steps = len(self.setup.listUpgrades(self.profile_id)[0])
        self.assertEqual(steps, 1)

    def test_update_user_actions(self):
        # check if the upgrade step is registered
        title = "Add new field audit_workflow to configlet"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        from collective.fingerpointing.interfaces import (  # noqa: E501
            IFingerPointingSettings,
        )
        from plone.registry.interfaces import IRegistry
        from zope.component import getUtility

        registry = getUtility(IRegistry)

        # simulate state on previous version
        record = IFingerPointingSettings.__identifier__ + ".audit_workflow"
        del registry.records[record]

        with self.assertRaises(KeyError):
            registry.forInterface(IFingerPointingSettings)

        # execute upgrade step and verify changes were applied
        self._do_upgrade(step)
        settings = registry.forInterface(IFingerPointingSettings)
        self.assertTrue(hasattr(settings, "audit_workflow"))
        self.assertEqual(settings.audit_workflow, True)


class To5TestCase(BaseUpgradeTestCase):

    from_ = "4"
    to_ = "5"

    def test_profile_version(self):
        version = self.setup.getLastVersionForProfile(self.profile_id)[0]
        self.assertEqual(version, self.from_)

    def test_registered_steps(self):
        steps = len(self.setup.listUpgrades(self.profile_id)[0])
        self.assertEqual(steps, 1)

    def test_update_user_actions(self):
        # check if the upgrade step is registered
        title = "Add new field audit_profile_imports to configlet"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        from collective.fingerpointing.interfaces import (  # noqa: E501
            IFingerPointingSettings,
        )
        from plone.registry.interfaces import IRegistry
        from zope.component import getUtility

        registry = getUtility(IRegistry)

        # simulate state on previous version
        record = (
            IFingerPointingSettings.__identifier__ + ".audit_profile_imports"
        )  # noqa: E501
        del registry.records[record]

        with self.assertRaises(KeyError):
            registry.forInterface(IFingerPointingSettings)

        # execute upgrade step and verify changes were applied
        self._do_upgrade(step)
        settings = registry.forInterface(IFingerPointingSettings)
        self.assertTrue(hasattr(settings, "audit_profile_imports"))
        self.assertEqual(settings.audit_profile_imports, True)


class To6TestCase(BaseUpgradeTestCase):

    from_ = "5"
    to_ = "6"

    def test_profile_version(self):
        version = self.setup.getLastVersionForProfile(self.profile_id)[0]
        self.assertEqual(version, self.from_)

    def test_registered_steps(self):
        steps = len(self.setup.listUpgrades(self.profile_id)[0])
        self.assertEqual(steps, 1)

    def test_add_audit_roles(self):
        # check if the upgrade step is registered
        title = "Add new field audit_roles to configlet"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        from collective.fingerpointing.interfaces import (  # noqa: E501
            IFingerPointingSettings,
        )
        from plone.registry.interfaces import IRegistry
        from zope.component import getUtility

        registry = getUtility(IRegistry)

        # simulate state on previous version
        record = IFingerPointingSettings.__identifier__ + ".audit_roles"
        del registry.records[record]

        with self.assertRaises(KeyError):
            registry.forInterface(IFingerPointingSettings)

        # execute upgrade step and verify changes were applied
        self._do_upgrade(step)
        settings = registry.forInterface(IFingerPointingSettings)
        self.assertTrue(hasattr(settings, "audit_roles"))
        self.assertEqual(settings.audit_roles, True)


class To7TestCase(BaseUpgradeTestCase):

    from_ = "6"
    to_ = "7"
    setup_permission = "collective.fingerpointing: Setup"
    title = "Take the Setup permission away from Site Administrator"

    def _roles(self):
        roles = self.portal.rolesOfPermission(self.setup_permission)
        return [r["name"] for r in roles if r["selected"]]

    def test_registered_steps(self):
        steps = len(self.setup.listUpgrades(self.profile_id)[0])
        self.assertEqual(steps, 2)

    def test_add_site_administrators_see_personal_data(self):
        title = "Add new field site_administrators_see_personal_data to configlet"
        step = self._get_upgrade_step_by_title(title)
        self.assertIsNotNone(step)

        from collective.fingerpointing.interfaces import IFingerPointingSettings
        from plone.registry.interfaces import IRegistry
        from zope.component import getUtility

        registry = getUtility(IRegistry)
        name = "site_administrators_see_personal_data"
        del registry.records[IFingerPointingSettings.__identifier__ + "." + name]
        with self.assertRaises(KeyError):
            registry.forInterface(IFingerPointingSettings)

        self._do_upgrade(step)
        settings = registry.forInterface(IFingerPointingSettings)
        self.assertFalse(getattr(settings, name))

    def test_remove_setup_from_site_administrator(self):
        step = self._get_upgrade_step_by_title(self.title)
        self.assertIsNotNone(step)

        # simulate state on previous version, plus a role of the site's own
        roles = ["Manager", "Reviewer", "Site Administrator"]
        self.portal.manage_permission(self.setup_permission, roles, acquire=False)

        self._do_upgrade(step)
        self.assertEqual(self._roles(), ["Manager", "Reviewer"])
        self.assertFalse(self.portal.acquiredRolesAreUsedBy(self.setup_permission))

    def test_site_administrator_already_removed(self):
        step = self._get_upgrade_step_by_title(self.title)
        self.portal.manage_permission(self.setup_permission, ["Manager"], acquire=True)

        self._do_upgrade(step)
        self.assertEqual(self._roles(), ["Manager"])
        self.assertTrue(self.portal.acquiredRolesAreUsedBy(self.setup_permission))
