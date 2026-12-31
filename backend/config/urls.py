from django.http import HttpResponse
from django.urls import path, re_path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from erp import views as v
from erp.security import Session

urlpatterns = [
    path("healthz", lambda request: HttpResponse("ok", content_type="text/plain")),
    path("api/session/", Session.as_view()),
    path("api/meta/", v.Meta.as_view()),
    path("api/dashboard/", v.Dashboard.as_view()),
    path("api/records/<str:key>/", v.Collection.as_view()),
    path("api/records/<str:key>/<int:pk>/", v.Detail.as_view()),
    path("api/actions/<str:op>/", v.Actions.as_view()),
    path("api/report/", v.Reports.as_view()),
    path("api/platform/", v.Platform.as_view()),
    path("api/public/<str:token>/", v.Public.as_view()),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    re_path("^(?!api/).*$", TemplateView.as_view(template_name="index.html")),
]
