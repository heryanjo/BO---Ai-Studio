from django.utils.cache import add_never_cache_headers


def private_responses(get_response):
    """Apply privacy headers to application routes after static assets are served."""

    def middleware(request):
        response = get_response(request)
        add_never_cache_headers(response)
        response["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob:; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    return middleware
