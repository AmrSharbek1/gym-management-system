from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc , context)

    if response is None:
        return None

    request = context.get('request')
    request_id = getattr(request , 'request_id' , None)

    if request_id:

        if not isinstance(response.data , dict):

            response.data = {"details": response.data}

        response.data['meta'] = {
                 "request_id": request_id,
        }

    return response