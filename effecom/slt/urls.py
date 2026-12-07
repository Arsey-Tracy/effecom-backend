from django.urls import path

from .views import SignTranslationStatusView, SignTranslationView

urlpatterns = [
    path("status/", SignTranslationStatusView.as_view(), name="slt-status"),
    path("translate/", SignTranslationView.as_view(), name="slt-translate"),
]
