"""
URL configuration for effecom project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path

from account.views import ActivityListView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("account.urls")),
    path("api/v1/", include("translation.urls_v1")),
    path(
        "api/v1/account/history/",
        ActivityListView.as_view(),
        name="activity-history",
    ),
    path("api/v1/translate/", include("translation.urls")),
    path("api/v1/tts/", include("tts.urls")),
    path("api/v1/stt/", include("stt.urls")),
    path("api/v1/", include("captions.urls")),
    path("api/v1/chat/", include("chat.urls")),
    path("api/v1/slt/", include("slt.urls")),
]
