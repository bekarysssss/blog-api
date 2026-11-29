from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.auths.mixins import ValidateSerializerMixin
from apps.auths.serializers import (
    UserLoginSerializer,
    UserProfileSerializer,
    UserRegisterSerializer,
)

ACCESS_TOKEN_HEADER = 'X-Access-Token'
REFRESH_TOKEN_HEADER = 'X-Refresh-Token'


class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)

    def post(self, request: Request, *args, **kwargs) -> Response:
        response = super().post(request, *args, **kwargs)
        access_token = response.data.pop('access', None)
        if access_token:
            response[ACCESS_TOKEN_HEADER] = access_token
        return response


class UserViewSet(ValidateSerializerMixin, viewsets.ViewSet):
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='register')
    def register(self, request: Request) -> Response:
        serializer = self.validate_data(UserRegisterSerializer, request.data)
        user = serializer.save()
        return Response(UserProfileSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], permission_classes=[AllowAny], url_path='login')
    def login(self, request: Request) -> Response:
        serializer = self.validate_data(UserLoginSerializer, request.data)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        headers = {
            ACCESS_TOKEN_HEADER: str(refresh.access_token),
            REFRESH_TOKEN_HEADER: str(refresh),
        }
        return Response(
            UserProfileSerializer(user).data,
            status=status.HTTP_200_OK,
            headers=headers,
        )

    @action(detail=False, methods=['get', 'patch'], permission_classes=[IsAuthenticated], url_path='me')
    def me(self, request: Request) -> Response:
        if request.method == 'GET':
            return Response(UserProfileSerializer(request.user).data, status=status.HTTP_200_OK)

        serializer = self.validate_data(
            UserProfileSerializer,
            request.data,
            instance=request.user,
            partial=True,
        )
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)