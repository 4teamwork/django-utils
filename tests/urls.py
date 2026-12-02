from django.urls import include
from django.urls import path
from rest_framework.permissions import IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from django_utils.authentication import SessionAuthentication
from django_utils.views.file_getter import FileGetterView


class StaffView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAdminUser]

    def get(self, request: Request) -> Response:
        return Response(status=204)


urlpatterns = [
    path("", include("django_utils.webhooks.delete_user.urls")),
    path("staff/", StaffView.as_view()),
    path("media/<str:file_info>/", FileGetterView.as_view(), name="media"),
]
