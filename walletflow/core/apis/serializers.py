from django.conf import settings
from rest_framework.exceptions import NotFound


class UserHookSerializer:
    def get_request(self):
        """Retrieve request from serializer context.

        Returns:
            Request: request object from serializer.
        """
        return self.context.get("request", None)

    def get_user(self):
        """Retrieve logged in user from request available in serializer context.

        Raises:
            NotFound: If request not available in context
            NotFound: If request does not have user attribute.

        Returns:
            User: Logged-in user's instance.
        """
        request = self.get_request()
        if not request:
            raise NotFound("User is not available")
        if not hasattr(request, "user"):
            raise NotFound("User is not available")
        return request.user if request.user.is_authenticated else None

    def get_user_token(self):
        """Retrieves the token from the request available in Serializer context.

        Returns:
        Token: Returns token for logged-in user's profile or None
        """
        request = self.get_request()
        if not request:
            raise NotFound(detail="User is not available")
        token_key = getattr(settings, "REST_AUTH", None)
        if not token_key:
            raise NotFound("User is not available")
        cookie_key = token_key.get("JWT_AUTH_COOKIE", None)
        if not cookie_key:
            raise NotFound("User is not available")
        token = request.COOKIES.get(cookie_key, None)
        if token:
            return token
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            return token
        raise NotFound("User is not available")
