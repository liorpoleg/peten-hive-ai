import factory

from core.fields.models import FormField


class FormFieldFactory(factory.django.DjangoModelFactory[FormField]):
    name = "comment"
    type = "text"
    order = 1
    required = False
    segel_only = False
    has_value = True
    staff_responses = True
    hanich_responses = True

    class Meta:
        model = "fields.FormField"
