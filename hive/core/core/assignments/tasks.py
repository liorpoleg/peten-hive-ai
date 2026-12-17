import logging
from typing import NamedTuple

import requests
from celery import shared_task
from django.conf import settings
from rest_framework_simplejwt.tokens import AccessToken

from core.assignments.models import Assignment
from core.management.models import CourseUser

logger = logging.getLogger(__name__)


class ServiceAccount(NamedTuple):
    token: AccessToken
    user: CourseUser


def get_service_account(username: str) -> ServiceAccount | None:
    try:
        user = CourseUser.objects.get(username=username)
    except CourseUser.DoesNotExist:
        return None
    token = AccessToken.for_user(user)
    token["user_id"] = user.id
    token["clearance"] = user.clearance
    return ServiceAccount(token, user)


@shared_task(name="on_assignment_creation", ignore_result=True)
def assignment_created(pk: int) -> None:
    if not (user := get_service_account(username="api")):
        logger.info("Could not find api account, skipping assignment created hook")
        return

    instance = Assignment.objects.get(pk=pk)
    if instance.exercise.on_creation_data == {}:
        return

    logger.info(f"contacting assignment service for user {instance.user.username}")
    try:
        requests.post(
            settings.HIVE_API_URL,
            json={
                "user_name": instance.user.username,
                "assignment_id": instance.pk,
                "exercise_id": instance.exercise.pk,
                "exercise_path": instance.exercise.local_metadata_path,
                "data": instance.exercise.on_creation_data,
            },
            headers={
                "Authorization": f"Bearer {user.token}",
            },
            timeout=1,
        )
    except requests.exceptions.Timeout:
        logger.exception(f"timeout contacting assignment service for user {instance.user.username}")
