"""Authenticated API calls must never follow redirects, even on the same host."""
from urllib.request import HTTPRedirectHandler, build_opener


class RejectRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # urllib raises HTTPError; no second request is issued.


def authenticated_urlopen(request, *, timeout):
    return build_opener(RejectRedirect()).open(request, timeout=timeout)
