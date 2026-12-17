"""
WSGI config for Core project.

This module contains the WSGI application used by Django's development server
and any production WSGI deployments.
"""

import os

# We defer to a DJANGO_SETTINGS_MODULE already in the environment, or default to core.settings.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

from django.core.wsgi import get_wsgi_application

# This application object is used by any WSGI server configured to use this
# file. This includes Django's development server, because WSGI_APPLICATION
# setting points here in core.settings.s
application = get_wsgi_application()
