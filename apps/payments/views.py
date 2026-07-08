"""Payment endpoints.

Manual payments are reviewed in the admin dashboard. This module exposes a
gateway callback/webhook stub so automated providers (bKash, Nagad, SSLCommerz)
can be wired in later without new URL plumbing.
"""
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt

from .gateways import get_gateway


@csrf_exempt
def gateway_webhook(request, gateway):
    """Generic webhook receiver — dispatches to the gateway's verify()."""
    handler = get_gateway(gateway)
    if handler.is_automatic:
        # A real implementation would look up the Payment by reference and settle it.
        return HttpResponse("ok")
    return HttpResponseBadRequest("Gateway does not support webhooks.")
