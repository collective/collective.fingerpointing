from collective.fingerpointing.interfaces import IFingerPointingSettings
from collective.fingerpointing.testing import INTEGRATION_TESTING
from collective.fingerpointing.testing import UninstallMixin
from logging import INFO
from plone import api
from plone.registry import field
from plone.registry.interfaces import IRegistry
from plone.registry.record import Record
from testfixtures import LogCapture
from zope.component import getUtility

import unittest


class RegistrySubscribersTestCase(unittest.TestCase, UninstallMixin):
    """Tests for plone.app.registry subscribers."""

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]

    def test_record_modified(self):
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.portal.set_registry_record("plone.site_title", "Audited")
            log.check(
                (
                    "collective.fingerpointing",
                    "INFO",
                    "user=test_user_1_ ip=None action=modify object=<Record plone.site_title>",
                ),  # noqa: E501
            )

    def test_new_record_modified(self):
        registry = getUtility(IRegistry)
        registry.records["collective.fingerpointing.new_field"] = Record(
            field.TextLine(title="New field")
        )
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.portal.set_registry_record(
                "collective.fingerpointing.new_field", "Descrição"
            )  # noqa: E501
            log.check(
                (
                    "collective.fingerpointing",
                    "INFO",
                    "user=test_user_1_ ip=None action=modify object=<Record collective.fingerpointing.new_field>",
                ),  # noqa: E501
            )

    def test_password_is_not_logged(self):
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.portal.set_registry_record("plone.smtp_pass", "s3cret")
        messages = [record.getMessage() for record in log.records]
        self.assertEqual(
            messages,
            ["user=test_user_1_ ip=None action=modify object=<Record plone.smtp_pass>"],
        )

    def test_own_settings_are_always_logged(self):
        prefix = IFingerPointingSettings.__identifier__
        message = "user=test_user_1_ ip=None action=modify object=<Record {}> value={}"
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.portal.set_registry_record(prefix + ".audit_registry", False)
            api.portal.set_registry_record("plone.site_title", "Not audited")
            api.portal.set_registry_record(prefix + ".audit_pas", False)
            api.portal.set_registry_record(prefix + ".audit_registry", True)
        self.assertEqual(
            [record.getMessage() for record in log.records],
            [
                message.format(prefix + ".audit_registry", False),
                message.format(prefix + ".audit_pas", False),
                message.format(prefix + ".audit_registry", True),
            ],
        )

    def test_susbcriber_ignored_when_package_not_installed(self):
        # registry events should not raise errors
        # if package is not installed
        self.uninstall()

        api.portal.set_registry_record("plone.site_title", "Not audited")
