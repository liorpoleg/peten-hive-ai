from collections.abc import Callable
from typing import Any, Generic

from django.core.exceptions import PermissionDenied
from rest_framework.fields import UUIDField
from rest_framework.serializers import (
    HiddenField,
    IntegerField,
    ModelSerializer,
    PrimaryKeyRelatedField,
    Serializer,
)

from core.api.models import MT
from core.management.models import Clearance


class ClearanceSerializer(Generic[MT]):
    """
    This class creates a serializer set.
    When created, serializers can be specified for each permission level.
    When accessed, a user will receive the serializer with as high a clearance as possible.
    That is, a Segel user will receive Segel, if Segel does not exist then Checker and only then Hanich.
    A Hanich serializer must allays be specified.

    This model works in this specific way (receiving serializers for each clearance in __init__), so as
    to support inheritance. In this model, a Segel serializer for one class may inherit from the same class's Hanich,
    as well as from another class.
    """

    def __init__(
        self,
        name: str,
        hanich: type[Serializer[MT]],
        checker: type[Serializer[MT]] | None = None,
        segel: type[Serializer[MT]] | None = None,
        admin: type[Serializer[MT]] | None = None,
    ) -> None:
        """
        Creates the serializer group.

        Args:
            name (str): The serializer name. Will be specified for each clearance to make them look nice in Swagger.
            hanich (Type[Serializer[MT]]): The serializer for Hanich. Must be specified.
            checker (Optional[Type[Serializer[MT]]], optional): The serializer for Checker. Defaults to None.
            segel (Optional[Type[Serializer[MT]]], optional): The serializer for Segel. Defaults to None.
            admin (Optional[Type[Serializer[MT]]], optional): The serializer for Admin. Defaults to None.
        """
        self._name = name
        self.Hanich = hanich
        self.Hanich.__name__ = self._name

        # Set the serializer class for each permission, and default to the one before it
        # This makes finding the correct one in runtime easier.
        if checker:
            self.Checker = checker
            self.Checker.__name__ = self._name
        else:
            self.Checker = self.Hanich

        if segel:
            self.Segel = segel
            self.Segel.__name__ = self._name
        else:
            self.Segel = self.Checker

        if admin:
            self.Admin = admin
            self.Admin.__name__ = self._name
        else:
            self.Admin = self.Segel

    def __str__(self) -> str:
        return self._name

    def get_serializer(self, clearance: int) -> type[Serializer[MT]]:
        """
        Gets the right view.

        Args:
            clearance (int): The current user's Clearance

        Raises:
            PermissionDenied: If an unknown clearance is specified.

        Returns:
            Type[Serializer[MT]]: Serializer class for that clearance.
        """
        match clearance:
            case Clearance.Admin:
                return self.Admin
            case Clearance.Segel:
                return self.Segel
            case Clearance.Checker:
                return self.Checker
            case Clearance.Hanich:
                return self.Hanich
            case _:
                raise PermissionDenied(f"Unknown clearance {clearance}")


class HideField(type):
    """
    Python magic.

    This metaclass makes the classes using it appear to inherit from HiddenField, while actually
    inheriting all methods from a different field type.

    Why do this?
    The reason is simple yet ugly.
    We sometimes have nested serializers - for example, queues allow accessing /queues/{id}/items.
    The items serializers needs the ID, and we want to pass it through the serializer like any other field to save and validate it.
    It is user input after all.
    So, we add it to the data in NestedView so it appears as if it was posted by the user.
    But now the serializer has a parent field, and shows it in the API!
    If we remove it from Meta, though, the serializer will ignore its value :(
    HiddenFields to the rescue.
    HiddenFields are fields that do not show in the API, used for adding time and stuff.
    But, as such, they refuse to take values from the user. This is not serializer logic, but the methods of HiddenField
    such as get_value simply ignore input and return the value specified in their default parameter (like time.now).
    And here's the magic. The only place that HiddenFields are checked to be hiddenFields (and not just used as
    any other field, internally doing their magic) - is when the API spec or the BrowsableAPI is created!
    So all we have to do to abuse this is create a class with the fields of a PrimaryKeyRelatedField, for example, that when one runs:
    isinstance(OurClass(), HiddenField) returns true!
    This is actually equivalent to: [HiddenField in OurClass.__mro__]
    So, we inherit from HiddenField (so its in __mro__) and patch every method we got from it to come from the parent we actually wanted.
    Easy and neat (and horribly hacky, but that's DRF's fault for not supporting a "hidden=true" parameter or just nested URLs in general...)
    """

    def __new__(cls: type[type], name: str, bases: tuple[type, ...], classdict: dict[str, Any]) -> type:
        # For every attribute HiddenField has (directly, not inherited - just what makes it a HiddenField)
        for attr in HiddenField.__dict__:
            # Override it with one from the class's base class (which will be the class we want to make a hidden version of)
            classdict[attr] = getattr(bases[0], attr)
        # Pretend to be a child of HiddenField
        bases = (HiddenField, *bases)
        # Create this abomination :)
        return type.__new__(cls, name, bases, classdict)


class HiddenPrimaryKeyRelatedField(PrimaryKeyRelatedField, metaclass=HideField):  # type: ignore[type-arg]
    """
    A PrimaryKeyRelatedField that does not appear in the API.
    Used for nesting e.g. /queues/{id}/items, where {id} is passed as a field from the view.
    """


class UUIDModelSerializer(ModelSerializer[MT]):
    """
    ModelSerializer for models with UUID primary keys (UUIDModel).
    Accepts a client-generated UUID on create, but prevents changing it on update.
    Subclasses only get the `id` field when they include "id" in Meta.fields.
    """

    id = UUIDField(required=False)

    def get_fields(self) -> dict[str, Any]:
        fields = super().get_fields()
        if self.instance is not None and "id" in fields:
            fields["id"].read_only = True
        return fields


def create_get_attr(instance: Any, attrs: dict[str, Any]) -> Callable[[str], Any]:
    def get_attr(attr_name: str) -> Any:
        if attr_name in attrs:
            return attrs[attr_name]
        if instance and hasattr(instance, attr_name):
            return getattr(instance, attr_name)
        return None

    return get_attr


class Order:
    id: int
    order: int


class OrderSerializer(Serializer[Order]):
    id = IntegerField()
    order = IntegerField()
