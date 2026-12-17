from enum import StrEnum

from rest_framework.request import Request

from core.management.models import CourseUser


class Method(StrEnum):
    """
    Defines all possible HTTP methods.
    """

    Get = "GET"
    Head = "HEAD"
    Options = "OPTIONS"
    Post = "POST"
    Put = "PUT"
    Patch = "PATCH"
    Delete = "DELETE"


class CourseRequest(Request):
    """
    Calms mypy down that all request users do have a clearance specified because they use the CourseUser model.
    """

    user: CourseUser
    method: Method
