from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """Base DRF exception handling hook.

    TODO: align the final error envelope and error codes with API_CONTRACT.md.
    """
    return exception_handler(exc, context)
