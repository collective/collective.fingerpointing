from collective.fingerpointing.interfaces import IFingerPointingSettings
from collective.fingerpointing.testing import INTEGRATION_TESTING
from collective.fingerpointing.testing import UninstallMixin
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.registry.interfaces import IRegistry
from zope.component import getUtility

import unittest


class ControlPanelTestCase(unittest.TestCase, UninstallMixin):

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        self.controlpanel = self.portal["portal_controlpanel"]

    def test_controlpanel_view_is_protected(self):
        from AccessControl import Unauthorized

        logout()
        with self.assertRaises(Unauthorized):
            self.portal.restrictedTraverse("@@fingerpointing-settings")

    def test_controlpanel_view_renders_the_settings(self):
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        view = self.portal.restrictedTraverse("@@fingerpointing-settings")
        html = view()
        for name in (
            "audit_pas",
            "audit_lifecycle",
            "audit_workflow",
            "audit_profile_imports",
            "audit_registry",
            "audit_iterate",
            "site_administrators_see_personal_data",
        ):
            self.assertIn("form.widgets." + name, html)

    def test_settings_can_be_turned_off(self):
        # a required Bool renders a checkbox the browser refuses to uncheck
        from zope.schema import getFields

        for name, field in getFields(IFingerPointingSettings).items():
            self.assertFalse(field.required, name)

    def test_controlpanel_installed(self):
        actions = [a.getAction(self)["id"] for a in self.controlpanel.listActions()]
        self.assertIn("fingerpointing", actions)

    def test_controlpanel_removed_on_uninstall(self):
        self.uninstall()

        actions = [a.getAction(self)["id"] for a in self.controlpanel.listActions()]
        self.assertNotIn("fingerpointing", actions)


class RegistryTestCase(unittest.TestCase, UninstallMixin):

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        self.registry = getUtility(IRegistry)
        self.settings = self.registry.forInterface(IFingerPointingSettings)

    def test_audit_pas_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_pas"))
        self.assertEqual(self.settings.audit_pas, True)

    def test_audit_roles_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_roles"))
        self.assertEqual(self.settings.audit_roles, True)

    def test_audit_lifecycle_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_lifecycle"))
        self.assertEqual(self.settings.audit_lifecycle, True)

    def test_audit_workflow_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_workflow"))
        self.assertEqual(self.settings.audit_workflow, True)

    def test_audit_profile_imports_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_profile_imports"))
        self.assertEqual(self.settings.audit_profile_imports, True)

    def test_audit_registry_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_registry"))
        self.assertEqual(self.settings.audit_registry, True)

    def test_audit_iterate_record_in_registry(self):
        self.assertTrue(hasattr(self.settings, "audit_iterate"))
        self.assertEqual(self.settings.audit_iterate, True)

    def test_site_administrators_see_personal_data_record_in_registry(self):
        self.assertFalse(self.settings.site_administrators_see_personal_data)

    def test_records_removed_on_uninstall(self):
        self.uninstall()

        records = [
            IFingerPointingSettings.__identifier__ + ".audit_pas",
            IFingerPointingSettings.__identifier__ + ".audit_roles",
            IFingerPointingSettings.__identifier__ + ".audit_lifecycle",
            IFingerPointingSettings.__identifier__ + ".audit_workflow",
            IFingerPointingSettings.__identifier__ + ".audit_profile_imports",
            IFingerPointingSettings.__identifier__ + ".audit_registry",
            IFingerPointingSettings.__identifier__ + ".audit_iterate",
            IFingerPointingSettings.__identifier__
            + ".site_administrators_see_personal_data",
        ]
        for r in records:
            self.assertNotIn(r, self.registry)
