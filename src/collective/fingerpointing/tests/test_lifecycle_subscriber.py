"""Tests for lifecycle subscriber.

Events are slightly different among Archetypes and Dexterity.
Also, Dexterity content types have different names.
"""

from collective.fingerpointing.testing import INTEGRATION_TESTING
from collective.fingerpointing.testing import UninstallMixin
from logging import INFO
from plone import api
from testfixtures import LogCapture

import transaction
import unittest


class LifeCycleSubscribersTestCase(unittest.TestCase, UninstallMixin):
    """Tests content type life cycle subscribers."""

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        with api.env.adopt_roles(["Manager"]):
            self.folder = api.content.create(self.portal, "Folder", "folder")

    def test_file_lifecicle(self):
        expected = (
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=create object=<File at /plone/folder/foo>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=modify object=<Folder at /plone/folder>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=remove object=<File at /plone/folder/foo>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=modify object=<Folder at /plone/folder>",
            ),  # noqa: E501
        )

        with LogCapture("collective.fingerpointing", level=INFO) as log:
            obj = api.content.create(self.folder, "File", "foo")
            obj.reindexObject()
            api.content.delete(obj)
            log.check(*expected)

    def test_folder_lifecicle(self):
        expected = (
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=create object=<Folder at /plone/folder/foo>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=modify object=<Folder at /plone/folder>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=remove object=<Folder at /plone/folder/foo>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=modify object=<Folder at /plone/folder>",
            ),  # noqa: E501
        )

        with LogCapture("collective.fingerpointing", level=INFO) as log:
            obj = api.content.create(self.folder, "Folder", "foo")
            obj.reindexObject()
            api.content.delete(obj)
            log.check(*expected)

    def test_image_lifecicle(self):
        expected = (
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=create object=<Image at /plone/folder/foo>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=modify object=<Folder at /plone/folder>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=remove object=<Image at /plone/folder/foo>",
            ),  # noqa: E501
            (
                "collective.fingerpointing",
                "INFO",
                "user=test_user_1_ ip=None action=modify object=<Folder at /plone/folder>",
            ),  # noqa: E501
        )

        with LogCapture("collective.fingerpointing", level=INFO) as log:
            obj = api.content.create(self.folder, "Image", "foo")
            obj.reindexObject()
            api.content.delete(obj)
            log.check(*expected)

    def _messages(self, log):
        """Return the logged events, without the changes to containers."""
        return [
            record.getMessage().split(" ip=None ")[1]
            for record in log.records
            if "action=modify" not in record.getMessage()
        ]

    def test_move(self):
        target = api.content.create(self.folder, "Folder", "target")
        obj = api.content.create(self.folder, "Document", "foo")
        transaction.savepoint(optimistic=True)  # needed to cut the object
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.content.move(obj, target)
        self.assertEqual(
            self._messages(log),
            [
                "action=move object=<Document at /plone/folder/target/foo> "
                "old_path=/plone/folder/foo"
            ],
        )

    def test_rename(self):
        obj = api.content.create(self.folder, "Document", "foo")
        transaction.savepoint(optimistic=True)  # needed to rename the object
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.content.rename(obj, new_id="bar")
        self.assertEqual(
            self._messages(log),
            [
                "action=rename object=<Document at /plone/folder/bar> "
                "old_path=/plone/folder/foo"
            ],
        )

    def test_move_folder_with_contents(self):
        # only the folder itself is logged, not its contents
        target = api.content.create(self.folder, "Folder", "target")
        source = api.content.create(self.folder, "Folder", "source")
        api.content.create(source, "Document", "foo")
        transaction.savepoint(optimistic=True)  # needed to cut the object
        with LogCapture("collective.fingerpointing", level=INFO) as log:
            api.content.move(source, target)
        self.assertIn("foo", target["source"])
        self.assertEqual(
            self._messages(log),
            [
                "action=move object=<Folder at /plone/folder/target/source> "
                "old_path=/plone/folder/source"
            ],
        )

    def test_susbcriber_ignored_when_package_not_installed(self):
        # content type life cycle events should not raise errors
        # if package is not installed
        self.uninstall()

        obj = api.content.create(self.folder, "Folder", "foo")
        obj.reindexObject()
        api.content.delete(obj)
