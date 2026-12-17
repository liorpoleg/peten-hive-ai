import json
import logging
from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend, ModelBackend
from django.contrib.auth.models import AbstractBaseUser
from django.http.request import HttpRequest
from ldap3 import ALL_ATTRIBUTES, SUBTREE, Connection, Server
from ldap3.core.exceptions import LDAPException

from core.management.models import Clearance

logger = logging.getLogger(__name__)
UserModel = get_user_model()


def ldap_get_user_data(user: str) -> Any:
    """
    Uses the LDAP MASTER USER to query the LDAP server and get the attributes of an ARAM user by account name,
    then returns the data as a json-parsed response object
    """
    server = Server(settings.LDAP_SETTINGS["HIVE_LDAP_PROVIDER"])
    connection = Connection(
        server,
        user=settings.LDAP_SETTINGS["HIVE_LDAP_MASTER_USER"],
        password=settings.LDAP_SETTINGS["HIVE_LDAP_MASTER_PASSWORD"],
    )
    connection.bind()
    connection.search(
        search_base=settings.LDAP_SETTINGS["HIVE_LDAP_SEARCH_DN_PATH"],
        search_scope=SUBTREE,
        search_filter=settings.LDAP_SETTINGS["HIVE_LDAP_SEARCH_FILTER"].format(user=user),
        attributes=ALL_ATTRIBUTES,
        get_operational_attributes=True,
    )
    return json.loads(connection.response_to_json())


def ldap_auth_user(user: str, password: str) -> bool:
    """
    Tries to authenticate LDAP with the provided crede and returns the result
    """
    # Get user data and extract dn
    user_data = ldap_get_user_data(user)
    if ("entries" not in user_data) or (len(user_data["entries"]) == 0):
        # Nonexistant user
        return False
    user_dn = user_data["entries"][0]["dn"]

    # Try to authenticate as the user and return the result
    server = Server(settings.LDAP_SETTINGS["HIVE_LDAP_PROVIDER"])
    connection = Connection(server, user=user_dn, password=password)
    connection.bind()
    status = connection.bound
    connection.unbind()  # type: ignore[no-untyped-call]
    return status


class LDAPAuthenticationBackend(BaseBackend):
    """
    An authentication backend that uses LDAP authentication with the provided env settings
    """

    # ARG002: django views require request
    def authenticate(  # type: ignore[override]
        self,
        request: HttpRequest | None,  # noqa: ARG002
        username: str | None = None,
        password: str | None = None,
    ) -> AbstractBaseUser | None:
        if not username or not password:
            return None
        try:
            user = UserModel.objects.get(username=username)
        except UserModel.DoesNotExist:
            return None

        try:
            if ldap_auth_user(username, password):
                return user
        except LDAPException:
            logger.exception("Failed LDAP login for: %s", username)
        return None


class NonHanichAuthenticationBackend(ModelBackend):
    """
    An authentication backend that uses The default django authentication excluding students
    """

    def authenticate(  # type: ignore[override]
        self, request: HttpRequest | None, username: str | None = None, password: str | None = None
    ) -> AbstractBaseUser | None:
        if not username or not password:
            return None

        if not UserModel.objects.filter(username=username).exclude(clearance=Clearance.Hanich).exists():
            return None

        return super().authenticate(request, username=username, password=password)
