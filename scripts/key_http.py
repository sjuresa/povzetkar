"""HTTP for scripts that send an API key in a request header: redirects are not followed."""

from __future__ import annotations

import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is answered as an HTTP error: urllib would send the key header on to the new location, which may be
    another origin or plain http."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def open_without_redirects(request: urllib.request.Request, timeout: float):
    return urllib.request.build_opener(NoRedirect).open(request, timeout=timeout)
