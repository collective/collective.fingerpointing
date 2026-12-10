.. image:: https://raw.githubusercontent.com/collective/collective.fingerpointing/master/docs/fingerpointing.png
    :align: left
    :alt: Finger Pointing
    :height: 100px
    :width: 100px

***************
Finger Pointing
***************

|version| |plone| |python| |license| |tests| |meta|

.. |version| image:: https://img.shields.io/pypi/v/collective.fingerpointing.svg
    :alt: Latest version on PyPI
    :target: https://pypi.org/project/collective.fingerpointing/
.. |plone| image:: https://img.shields.io/pypi/frameworkversions/plone/collective.fingerpointing.svg
    :alt: Supported Plone versions
    :target: https://pypi.org/project/collective.fingerpointing/
.. |python| image:: https://img.shields.io/pypi/pyversions/collective.fingerpointing.svg
    :alt: Supported Python versions
    :target: https://pypi.org/project/collective.fingerpointing/
.. |license| image:: https://img.shields.io/pypi/l/collective.fingerpointing.svg
    :alt: License
    :target: https://github.com/collective/collective.fingerpointing/blob/master/docs/LICENSE.txt
.. |tests| image:: https://github.com/collective/collective.fingerpointing/actions/workflows/test-matrix.yml/badge.svg?branch=master
    :alt: Result of the tests
    :target: https://github.com/collective/collective.fingerpointing/actions/workflows/test-matrix.yml
.. |meta| image:: https://github.com/collective/collective.fingerpointing/actions/workflows/meta.yml/badge.svg?branch=master
    :alt: Result of the code quality checks
    :target: https://github.com/collective/collective.fingerpointing/actions/workflows/meta.yml

Finger Pointing keeps an audit log of a Plone site: who did what, when, and from which IP address.
It helps you to detect misuse, to investigate incidents, and to meet the logging requirements of NIS2.

It records:

- who logged in or out, and which logins failed;
- who changed passwords, user properties, group memberships, and global or local roles;
- who created, modified, moved, removed, published, checked out or checked in content;
- who changed the configuration of the site (registry records, add-on installs).

Events are written as plain text or JSON to a separate file, to syslog, or to standard output.
From there, a log monitoring tool like SigNoz_, Grafana Loki, Graylog, Elastic or Wazuh can store them and raise alerts.
Administrators can also read and search the audit log in Plone itself.

.. _SigNoz: https://signoz.io

- **Security officers**: read `For security officers`_ on what is logged, what is not, and how to protect the logs.
- **Administrators and developers**: go to Installation_ and Configuration_.

.. contents:: Table of Contents

For security officers
=====================

In short
--------

- Every event has a time, a user, an IP address, an action and its details.
- All groups of events are switched on when the add-on is activated.
- The password fields of forms and requests are never logged. For changes to user properties, only the names of the properties are logged, not their values.
- User input cannot forge log lines: line breaks are escaped.
- Failed logins have level ``WARNING``, so you can easily set an alert on them.
- The code is open source, and every change is tested automatically.

NIS2
----

No tool makes an organisation NIS2 compliant: that also takes policies, procedures and people.
Finger Pointing delivers the log events of the Plone site that you need for it.

`Implementing Regulation (EU) 2024/2690`_ lists in section 3.2.3 of its annex what logs should include, where appropriate.
That regulation applies to specific digital service providers, but the list is a useful checklist for others as well.
These are the points that concern a website:

.. list-table::
    :header-rows: 1
    :widths: 40 60

    * - The logs should include
      - What Finger Pointing logs
    * - \(b) creation, modification or deletion of users, and extension of permissions
      - Users and groups created and removed, changes to user properties, group memberships, global roles, and local roles set on the sharing page
    * - \(c) access to systems and applications
      - Logins and logouts. Viewing pages is not logged: use the access log of your web server for that
    * - \(d) authentication-related events
      - Logins, logouts, failed logins, password changes and password reset requests
    * - \(e) activities performed by administrative accounts
      - The same events as for any other user, with the user id of the administrator
    * - \(f) changes to critical configuration
      - Settings in the registry, which most control panels use, and add-ons installed or uninstalled
    * - \(k) activation, stopping and pausing of logs
      - Switching a group of events on or off in the control panel, and uninstalling Finger Pointing. These are always logged

Network traffic, system resources, physical access and the like have to be logged elsewhere.

.. _`Implementing Regulation (EU) 2024/2690`: https://eur-lex.europa.eu/eli/reg_impl/2024/2690/oj

Protecting the logs
-------------------

A log on the web server itself can be changed by anyone who has taken over that server.
So we recommend to:

- **Send the events to a separate system** right away, where the website and its administrators cannot change or delete them.
  See `Sending audit events to a log monitoring tool`_.
- **Set the retention period there**, and back up the logs.
  Finger Pointing can only limit the size of its own log file, not the age of the events in it.
- **Encrypt the transport.**
  The syslog handler does not support TLS: send events to a collector on the same host or private network, and let that forward them encrypted.
- **Restrict access to the log file**, if you use one.
  It gets the default file permissions of the Plone process, so other users on the server may be able to read it.
- **Let your proxy overwrite** the ``CF-Connecting-IP`` and ``X-Forwarded-For`` request headers.
  Finger Pointing trusts them, so a client could otherwise log a false IP address.
- **Synchronise the clocks** of your servers.
  The JSON format logs the time in UTC, the text format in the local time of the server.

Good events to set an alert on:

- many ``login failed`` events for one login name or from one IP address;
- ``roles change`` events that give someone the role Manager or Site Administrator;
- ``modify`` events for records with ``IFingerPointingSettings`` in their name: someone changes what is logged;
- ``profile imported`` with the id ``collective.fingerpointing:uninstall``: someone stops the logging;
- no events at all for an unusually long time.

Personal data
-------------

The audit log contains personal data: user ids, login names and IP addresses.
Only give access to people who need it, and do not keep the events longer than necessary.

- Three permissions control access in Plone:

  - ``collective.fingerpointing: View Audit Log``: view the audit log. By default for Manager and Site Administrator.
  - ``collective.fingerpointing: View Personal Data``: see user names and full IP addresses in the audit log. By default for Manager only.
    Without it, user names are hidden, also in the details of events, and IP addresses are shortened to their network: the last two parts of an IPv4 address and all but the first 48 bits of an IPv6 address are zeroed, so that the subnet of a department in an internal network is hidden too.
    The search then only finds what is shown.
    To show them in full to Site Administrators, switch on "Allow Site Administrators to see IP addresses and user names?" in the control panel.
  - ``collective.fingerpointing: Setup``: change the settings. By default for Manager only, so that nobody else can switch off the auditing of their own actions.

  You can change that with a ``rolemap.xml`` in your own add-on, for instance to give access to a role for security officers.
- Hiding user names in the audit log view does not hide all personal data.
  Paths of content can contain a user name, like the folder of a member.
  The log file, syslog and standard output always contain the full events.
- For a failed login, the login name is logged as it was typed.
  Now and then somebody types a password there by mistake.
- The registry audit logs which setting was changed, not its new value: a value can be a password, an API key or personal data.
  Only for the settings of Finger Pointing itself the value is logged, to show whether logging was switched on or off.

What is not logged
------------------

- Viewing or downloading content.
- Failed logins with HTTP basic authentication, or with a login method that does not use the login form or the ``@login`` endpoint, like single sign-on.
  Log those in the proxy or at the identity provider.
- Successful logins with such a method, unless it fires the login event of Plone.
  What those users do after that is logged as usual.
- Local roles that are not set on the sharing page or with the ``@sharing`` endpoint, for instance by code or in the Zope Management Interface.
- Most other changes in the Zope Management Interface, like changes to permissions.
- Anything in a Plone site where the add-on is not activated: activate it in every site of your Zope instance.

Events are logged at the moment they happen.
If the request fails after that, Plone undoes the change, but the event stays in the log.
When Plone retries a request, an event can be logged twice.

Installation
============

Add ``collective.fingerpointing`` to the dependencies of your project, for instance in ``pyproject.toml``:

.. code-block:: toml

    dependencies = [
        "collective.fingerpointing",
    ]

Or, in a buildout-based installation, to the eggs of your instance:

.. code-block:: ini

    [buildout]
    ...
    eggs =
        collective.fingerpointing

Go to the 'Site Setup' page in a Plone site and click on the 'Add-ons' link.

Check the box next to Finger Pointing and click the 'Activate' button.

When you upgrade from 2.0 or older, run the upgrade step of Finger Pointing in the 'Add-ons' control panel:
it adds the setting for the new role audit.

Configuration
=============

By default, Finger Pointing logs audit events to the Zope event log only.
Use the settings below to write them to a dedicated destination.
Audit events are also logged to the Zope event log, except with the ``stream`` handler.

Set them in ``zope.conf``:

.. code-block:: ini

    <product-config collective.fingerpointing>
        audit-log /var/log/plone/audit.log
        audit-log-max-size 10MB
        audit-log-old-files 30
    </product-config>

For buildout, add this to ``zope-conf-additional`` of your instance part.

Or set them as environment variables, which is easier in containers:
the name of the variable is the name of the setting in uppercase, with dashes replaced by underscores and a ``FINGERPOINTING_`` prefix.
Environment variables override the settings in ``zope.conf``.

.. code-block:: shell

    FINGERPOINTING_AUDIT_LOG_HANDLER=stream
    FINGERPOINTING_AUDIT_LOG_FORMAT=json

When the instance is generated by cookiecutter-zope-instance (``instance.yaml``), use its ``environment`` setting:

.. code-block:: yaml

    default_context:
        environment:
            FINGERPOINTING_AUDIT_LOG_HANDLER: stream
            FINGERPOINTING_AUDIT_LOG_FORMAT: json

audit-log-handler
    Where to write audit events: ``file``, ``syslog`` or ``stream``.
    Defaults to ``file`` when ``audit-log`` is set; without either setting, audit events are only logged to the Zope event log.

    ``file``
        A dedicated audit log file, named by ``audit-log``.
        This is the only handler that enables the audit log view.
    ``syslog``
        A syslog server, see ``audit-syslog-address``.
        Messages are tagged with ``collective.fingerpointing``.
    ``stream``
        Standard output, for container log collectors.
        Audit events are then *not* logged to the Zope event log as well, as that usually goes to standard output too.
audit-log-format
    ``text`` (the default): ``user=admin ip=10.0.0.1 action=login``, as in older versions.
    ``json``: one JSON object per line, see `Log formats`_.
audit-log
    The filename of the audit log. Add file name to create Finger Pointing audit file.
audit-log-max-size
    Maximum size of audit log file, in bytes or with a ``KB``, ``MB`` or ``GB`` suffix. Adding this max size enables log rotation.
audit-log-old-files
    Number of previous log files to retain when log rotation is enabled. Defaults to 1.
audit-syslog-address
    ``host:port``, ``host`` (port 514), ``[ipv6]:port`` or the path of a unix socket like ``/dev/log``.
    Defaults to ``localhost``.
audit-syslog-socktype
    ``udp`` (the default) or ``tcp``.
    Prefer ``tcp``: UDP silently drops messages when the network or the syslog server is busy.
    Over TCP each message ends with a newline (RFC 6587 non-transparent framing), which rsyslog, syslog-ng and the OpenTelemetry Collector accept.
audit-syslog-facility
    The syslog facility, like ``user`` (the default), ``auth``, ``authpriv`` or ``local0`` – ``local7``.

If Finger Pointing cannot connect to the syslog server at startup, it logs an error and falls back to the Zope event log, rather than keeping Zope from starting.

Log formats
-----------

The ``text`` format is the format of older versions:

.. code-block:: console

    2026-10-26 10:24:19,717 - INFO - user=admin ip=10.0.0.1 action=login
    2026-10-26 10:24:28,415 - WARNING - user=- ip=10.0.0.2 action=login failed login=admin
    2026-10-26 10:25:02,108 - INFO - user=admin ip=10.0.0.1 action=local roles change object=<Folder at /plone/news> principal=editors roles=Editor,Reader old_roles=Reader

The ``json`` format writes one object per line, with the details of the event under ``details`` and content objects as their path, UID and type:

.. code-block:: json

    {"timestamp": "2026-10-26T09:25:02.108Z", "level": "INFO", "logger": "collective.fingerpointing", "action": "local roles change", "user": "admin", "ip": "10.0.0.1", "method": "POST", "url": "https://example.org/++api++/news/@sharing", "details": {"object": {"path": "/plone/news", "uid": "6f1c9b3e0f6a4a5c9e1d2b7a8c3d4e5f", "type": "Folder"}, "principal": "editors", "roles": ["Editor", "Reader"], "old_roles": ["Reader"]}}

Failed logins are logged with level ``WARNING``, all other events with level ``INFO``.
Values are written on a single line: newlines in user input, like a login name, are escaped in the text format.
The password fields of forms and requests are never logged, and for property changes only the names of the properties are logged, not their values.

Audit events
------------

Each group of events can be switched on and off in the control panel.

Audit Authentication Service
    - ``login``: login, through the Classic UI login form or the ``@login`` endpoint (Volto)
    - ``logout``: logout
    - ``login failed``: failed login, through the Classic UI login form or the ``@login`` endpoint
    - ``create``: user or group created
    - ``remove``: user or group removed
    - ``add to group``, ``remove from group``: user added to or removed from a group
    - ``password change``: a new password was set: in the personal preferences, by an administrator, or with a password reset link
    - ``password reset request``: a password reset link was requested, through the Classic UI form, the ``@users`` endpoint (Volto) or the mail to a new user; the password has not changed yet.
      The JSON format leaves out the URL of the password reset form, because it contains the reset token.
    - ``properties change``: user properties changed, like the email address
Audit Role Assignments
    - ``roles change``: global roles of a user or group changed
    - ``local roles change``: local roles changed, through the Classic UI sharing view or the ``@sharing`` endpoint (Volto)
    - ``local roles inheritance``: inheritance of local roles switched on or off
Audit Content Type Life Cycle
    - ``create``, ``modify``, ``remove``: content created, modified or removed
    - ``move``, ``rename``: content moved to another folder or renamed, with its old path.
      For a folder, only the folder itself is logged, not its contents.
Audit Workflow Transitions
    - ``workflow transition``: workflow transition, like publishing
Audit Profile Imports
    - ``profile imported``: Generic Setup profile imported, like add-on installs and uninstalls.
      Uninstalling Finger Pointing itself is always logged, also when this group is switched off.
Audit Registry
    - ``modify``: registry record modified, like settings in control panels; only the name of the record, not its value.
      Changes to the settings of Finger Pointing are always logged, with their value, also when this group is switched off.
Audit Iterate
    - ``checkout``, ``checkin``, ``cancel checkout``: working copies of plone.app.iterate

Plone does not fire events for failed logins and global role changes, and its event for local role changes does not tell what has changed.
Finger Pointing detects failed logins from the request, and patches the role manager of PlonePAS and the sharing view of plone.app.workflow to fire events of its own for role changes:
``IPrincipalRolesModifiedEvent``, ``ILocalRolesModifiedEvent`` and ``ILocalRolesInheritanceModifiedEvent`` in ``collective.fingerpointing.interfaces``.
Other packages can subscribe to these as well.

With Products.PluggableAuthService 4.3 or later, which fires role events of its own, Finger Pointing uses those instead of patching ``assignRoleToPrincipal`` and ``removeRoleFromPrincipal``.
PlonePAS sets all roles of a user at once in ``assignRolesToPrincipal`` (used by the Users and Groups control panel and ``@users``) without these events, so that method is still patched.
With an older Products.PluggableAuthService, Finger Pointing logs a warning at startup to pin it to 4.3 or newer.

Sending audit events to a log monitoring tool
---------------------------------------------

When Plone runs in containers whose logs are already collected, by Grafana Alloy, the OpenTelemetry Collector, Fluent Bit or the like, the simplest setup is:

.. code-block:: shell

    FINGERPOINTING_AUDIT_LOG_HANDLER=stream
    FINGERPOINTING_AUDIT_LOG_FORMAT=json

Every audit event is then one JSON line in the container log.
Recognise them by ``"logger": "collective.fingerpointing"`` and parse them as JSON, so you can query and alert on fields like ``action`` and ``ip``.
For instance with Grafana Alloy and Loki:

.. code-block:: text

    loki.process "containers" {
        stage.match {
            selector = `{service=~".+_backend"} |= "\"logger\": \"collective.fingerpointing\""`

            stage.json {
                expressions = { action = "", level = "", user = "", ip = "" }
            }
            // a few dozen values: fine as labels
            stage.labels {
                values = { action = "", level = "" }
            }
            // too many values for labels
            stage.structured_metadata {
                values = { user = "", ip = "" }
            }
        }

        forward_to = [loki.write.default.receiver]
    }

Alternatively, send audit events to the syslog receiver of a collector, so they are kept apart from the other logs:

.. code-block:: shell

    FINGERPOINTING_AUDIT_LOG_HANDLER=syslog
    FINGERPOINTING_AUDIT_LOG_FORMAT=json
    FINGERPOINTING_AUDIT_SYSLOG_ADDRESS=alloy:1514
    FINGERPOINTING_AUDIT_SYSLOG_SOCKTYPE=tcp
    FINGERPOINTING_AUDIT_SYSLOG_FACILITY=authpriv

Usage
=====

Go to 'Site Setup' and select 'Finger Pointing' and enable the events you want to keep an eye on.

.. figure:: https://raw.githubusercontent.com/collective/collective.fingerpointing/master/docs/controlpanel.png
    :align: center
    :alt: The control panel with a setting for each group of events
    :width: 768px

    The Finger Pointing control panel configlet.

Finger Pointing will start logging the selected events:

.. code-block:: console

    2026-10-26 10:23:41 INFO    [fingerpointing common] Logging audit information to /var/log/plone/audit.log
    2026-10-26 10:23:56 INFO    [Zope] Ready to handle requests
    2026-10-26 10:24:19 INFO    [collective.fingerpointing] user=admin ip=127.0.0.1 action=logout
    2026-10-26 10:24:28 INFO    [collective.fingerpointing] user=admin ip=127.0.0.1 action=login

These events are also logged in the audit log file:

.. code-block:: console

    2026-10-26 10:24:19,717 - INFO - user=admin ip=127.0.0.1 action=logout
    2026-10-26 10:24:28,415 - INFO - user=admin ip=127.0.0.1 action=login

An audit log view is available in the user menu to users with the `collective.fingerpointing: View Audit Log` permission.
It shows the events in a table, newest first, and can be filtered:

.. figure:: https://raw.githubusercontent.com/collective/collective.fingerpointing/master/docs/audit-log-view.png
    :align: left
    :alt: The audit log view: a table of events with filter and pagination
    :width: 768px

    The Finger Pointing audit log view.

.. figure:: https://raw.githubusercontent.com/collective/collective.fingerpointing/master/docs/audit-log-search.png
    :align: left
    :alt: The audit log view filtered on "login", with two logins and a failed login
    :width: 768px

    The audit log view, filtered on "login".

The audit log view is only available with the ``file`` handler.
Without an audit log file you'll see a warning in the event log at startup;
audit events will be normally logged to the Zope event log.

Compatibility
=============

Version 2.x supports:

========= ====================
Plone     Python
========= ====================
6.2       3.11, 3.12, 3.13, 3.14, 3.15
========= ====================

Both Classic UI and Volto (through plone.restapi) are supported.

Use version 1.8.x for Plone 4.3, 5.1, 5.2 and 6.0 on Python 2.7 or 3.6 – 3.9.

Translations
============

This product has been translated into

- Brazilian Portuguese
- Chinese Simplified
- French
- German
- Spanish


Support
=======

Got an idea? Found a bug? Let us know by `opening a support ticket`_.

Did you find a security problem? Please do not open a public ticket, but `report it to the Plone security team`_.

.. _`opening a support ticket`: https://github.com/collective/collective.fingerpointing/issues
.. _`report it to the Plone security team`: https://plone.org/security/report

Development
===========

Run the tests against the constraints of a Plone release with tox, for instance:

.. code-block:: shell

    uvx --with tox-uv tox -e py313-plone62
