"""Expose SiteSetting to every template as ``site``."""
from .models import SiteSetting


def site_settings(request):
    return {"site": SiteSetting.load()}
