"""Generated from Hive api/core.yaml; do not edit by hand."""

from typing import TypedDict


class Operation(TypedDict):
    """One generated OpenAPI operation used by HiveMCP."""

    method: str
    path: str
    query_parameters: tuple[str, ...]


SPEC_VERSION = '7.2.0'

OPERATIONS: dict[str, Operation] = {
    'assignments_list': {
        'method': 'GET',
        'path': '/api/core/assignments/',
        'query_parameters': (
            'exercise__id',
            'exercise__parent_module__id',
            'exercise__parent_module__parent_subject__id',
            'exercise__tags__id__in',
            'queue__id',
            'user__classes__id',
            'user__classes__id__in',
            'user__id__in',
            'user__mentor__id',
            'user__mentor__id__in',
            'user__program__id__in',
        ),
    },
    'assignments_responses_list': {
        'method': 'GET',
        'path': '/api/core/assignments/{parentId}/responses/',
        'query_parameters': (),
    },
    'assignments_responses_student_files_retrieve': {
        'method': 'GET',
        'path': '/api/core/assignments/{parentId}/responses/{id}/student_files/',
        'query_parameters': (),
    },
    'course_exercises_fields_list': {
        'method': 'GET',
        'path': '/api/core/course/exercises/{parentId}/fields/',
        'query_parameters': (),
    },
    'course_exercises_list': {
        'method': 'GET',
        'path': '/api/core/course/exercises/',
        'query_parameters': (
            'id',
            'parent_module__id',
            'parent_module__parent_subject__id',
            'parent_module__parent_subject__parent_program__id__in',
            'queue__id',
            'tags__id__in',
        ),
    },
    'course_modules_list': {
        'method': 'GET',
        'path': '/api/core/course/modules/',
        'query_parameters': (
            'parent_subject__id',
            'parent_subject__parent_program__id__in',
        ),
    },
    'course_programs_list': {
        'method': 'GET',
        'path': '/api/core/course/programs/',
        'query_parameters': (
            'id__in',
        ),
    },
    'course_subjects_list': {
        'method': 'GET',
        'path': '/api/core/course/subjects/',
        'query_parameters': (
            'parent_program__id__in',
        ),
    },
    'help_list': {
        'method': 'GET',
        'path': '/api/core/help/',
        'query_parameters': (
            'created_by',
            'current',
            'for_exercise__id',
            'for_exercise__parent_module__id',
            'for_exercise__parent_module__parent_subject__id',
            'free_text',
            'help_status__in',
            'help_type__in',
            'limit',
            'offset',
            'ordering',
            'user__classes__id',
            'user__classes__id__in',
            'user__id__in',
            'user__mentor__id',
            'user__mentor__id__in',
            'user__program__id__in',
        ),
    },
    'management_users_list': {
        'method': 'GET',
        'path': '/api/core/management/users/',
        'query_parameters': (
            'classes__id__in',
            'clearance__in',
            'id__in',
            'mentor__id',
            'mentor__id__in',
            'program__id__in',
            'program_checker__id__in',
        ),
    },
    'queues_list': {
        'method': 'GET',
        'path': '/api/core/queues/',
        'query_parameters': (
            'class__id',
            'mentor__id',
            'module',
            'module__isnull',
            'program__id__in',
            'user',
            'user__isnull',
        ),
    },
    'queues_retrieve': {
        'method': 'GET',
        'path': '/api/core/queues/{id}/',
        'query_parameters': (),
    },
    'token_create': {
        'method': 'POST',
        'path': '/api/core/token/',
        'query_parameters': (),
    },
    'token_refresh_create': {
        'method': 'POST',
        'path': '/api/core/token/refresh/',
        'query_parameters': (),
    },
}
