from typing import Any, Type

from django.db.models import Model
from rest_framework.serializers import BaseSerializer

class ValidateSerializerMixin:
    def validate_data(
            self,
            serializer_class: Type[BaseSerializer],
            data: Any,
            instance: Model | None = None,
            partial: bool = False,
    ) -> BaseSerializer:
        serializer = serializer_class(instance=instance, data = data, partial=partial)
        serializer.is_valid(raise_exception=True)
        return serializer