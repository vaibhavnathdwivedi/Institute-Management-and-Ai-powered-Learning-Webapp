from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseNotFound
from django.conf import settings
import os
import json

def homepage(request):
    return render(request, "landingPage/index.html")

def favicon(request):
    favicon_path = os.path.join(settings.STATIC_ROOT, 'favicon.ico')
    if os.path.exists(favicon_path):
        with open(favicon_path, 'rb') as f:
            return HttpResponse(f.read(), content_type='image/x-icon')
    return HttpResponseNotFound()

def pwa_manifest(request):
    """
    Serve manifest.json from STATIC_ROOT so it looks like /manifest.json.
    """
    manifest_path = os.path.join(settings.STATIC_ROOT, "pwa", "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = f.read()
        return HttpResponse(data, content_type="application/manifest+json")
    return HttpResponseNotFound("manifest not found")

def service_worker(request):
    """
    Serve serviceworker.js from STATIC_ROOT so it looks like /serviceworker.js.
    VERY important: we set correct content-type and scope.
    """
    sw_path = os.path.join(settings.STATIC_ROOT, "pwa", "serviceworker.js")
    if os.path.exists(sw_path):
        with open(sw_path, "r", encoding="utf-8") as f:
            js = f.read()
        resp = HttpResponse(js, content_type="application/javascript")
        # Let this service worker control '/' even though the file is not physically at /
        resp["Service-Worker-Allowed"] = "/"
        return resp
    return HttpResponseNotFound("service worker not found")