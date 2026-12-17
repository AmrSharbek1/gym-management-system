def get_paginated_response(
    *, pagination_class, serializer_class, queryset, request, view
):
    pagination = pagination_class()
    page = pagination.paginate_queryset(queryset, request, view=view)
    serializer = serializer_class(page, many=True)
    return pagination.get_paginated_response(serializer.data)
