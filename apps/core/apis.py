from rest_framework.views import APIView


class BaseAPIView(APIView):
    """Shared APIView base class.

    Add only genuinely cross-domain behavior here. Keep business logic in services
    and read queries in selectors.
    """
