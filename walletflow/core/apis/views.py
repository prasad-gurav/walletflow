# pyright: reportAttributeAccessIssue=false
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page

# Third-party imports
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet


def get_api_cache_prefix(api_name: str) -> str:
    return f"api_{api_name}"


class QuerysetFilterMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        for key, value in self.request.query_params.items():
            if key == "page" or key == "page_size":
                continue
            if key in self.allowed_query_params:
                queryset = queryset.filter(**{key: value})
            else:
                return queryset.none()
        return queryset


class ActionViewSet(ModelViewSet):
    """Generic action view set to encapsulate additional operation
    support along with normal CRUD operations.
    Adds support to inject event_notification data in response if
    request object contains any.

    Adds support for below additional operations:
    - save : To be used to modify objects in-conjunction with update
    - add: To be used to add additional relationships to objects
    - remove: To be used to remove existing relationships with objects.
    - validate: To be used to only run serializer validations without updating.

    Returns:
        Response: JSON response for the operation along with status
            and necessary headers as per REST API standards.
    """

    list_serializer = None
    create_serializer = None
    retrieve_serializer = None
    update_serializer = None
    delete_serializer = None
    save_serializer = None
    add_serializer = None
    remove_serializer = None
    validate_serializer = None
    permission_classes = [
        IsAuthenticated,
    ]

    def response_data(self, request, serializer):
        data = serializer.data
        event_notification = getattr(request, "event_notification", None)
        if event_notification:
            setattr(data, "notification", event_notification)
        return data

    def get_loggedin_user_profile(self):
        if self.request.user:
            return self.request.user.profile
        raise

    def get_serializer_class(self):
        attr = f"{self.action}_serializer"
        assert hasattr(self, attr) is not None, (
            "'%s' should either include a `%s` attribute,"
            "or override the `get_serializer_class` method."
            % (self.__class__.__name__, attr)
        )
        return getattr(self, attr)

    def create(self, request, *args, **kwargs):
        self.action = "create"
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)

        data = self.response_data(request=request, serializer=serializer)
        return Response(data, status=status.HTTP_201_CREATED, headers=headers)

    def list(self, request, *args, **kwargs):
        self.action = "list"
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)

        data = self.response_data(request=request, serializer=serializer)
        return Response(data)

    def retrieve(self, request, *args, **kwargs):
        self.action = "retrieve"
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = self.response_data(request=request, serializer=serializer)
        return Response(data)

    def update(self, request, *args, **kwargs):
        self.action = "update"
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, "_prefetched_objects_cache", None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        data = self.response_data(request=request, serializer=serializer)
        return Response(data)

    def destroy(self, request, *args, **kwargs):
        self.action = "delete"
        return super().destroy(request, *args, **kwargs)

    def generate_response(self, data, status):
        data = {"details": data}
        event_notification = getattr(self.request, "event_notification", None)
        if event_notification:
            data.update({"event_notification": event_notification})

        return Response(data, status=status)

    def action_add(self, request, *args, **kwargs):
        self.action = "add"
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data, status = serializer.save()
        return self.generate_response(data, status)

    def action_save(self, request, *args, **kwargs):
        self.action = "save"
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data, status = serializer.save()
        return self.generate_response(data, status)

    def action_remove(self, request, *args, **kwargs):
        self.action = "remove"
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data, status = serializer.save()
        return self.generate_response(data, status)

    def action_validate(self, request, *args, **kwargs):
        self.action = "validate"
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = self.response_data(request=request, serializer=serializer)
        return Response(data, status=status.HTTP_200_OK)


class CacheMixinViewset:
    """
    Generic MixInViewSet with caching mechanism for response.
    """

    @method_decorator(cache_page(60 * 60 * 1))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(cache_page(60 * 60 * 1))
    def get(self, *args, **kwargs):
        return super().get(*args, **kwargs)
