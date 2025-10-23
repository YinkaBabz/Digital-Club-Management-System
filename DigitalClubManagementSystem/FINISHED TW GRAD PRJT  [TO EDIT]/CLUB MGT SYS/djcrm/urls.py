"""
URL configuration for djcrm project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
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
from django.urls import path,include
from leads.views import landing_page,LandingPageView,SignUpView,StudentSignupView,CustomLoginView
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.views import LoginView,LogoutView,PasswordResetView,PasswordResetDoneView,PasswordResetConfirmView,PasswordResetCompleteView
#from leads.views import home_page

urlpatterns = [
    path("admin/", admin.site.urls),
    path("",LandingPageView.as_view(),name="landing_page"),
    path("leads/",include("leads.urls",namespace="leads")),
    path("agents/",include("agents.urls",namespace="agents")),
    path("login/",CustomLoginView.as_view(),name="login"),
    path('logout/',LogoutView.as_view(),name='logout'),
    path("signup/",SignUpView.as_view(),name="signup"),
    path("student-signup/",StudentSignupView.as_view(),name="student_signup"),
    path("reset-password/",PasswordResetView.as_view(),name="reset_password"),
    path("password_reset_done/",PasswordResetDoneView.as_view(),name="password_reset_done"),
    path("password_reset_confirm/<uidb64>/<token>/",PasswordResetConfirmView.as_view(),name="password_reset_confirm"),
    path("password_reset_complete/",PasswordResetCompleteView.as_view(),name="password_reset_complete")
]
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root= settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root= settings.MEDIA_ROOT)

#------------------------------------SECOND PHASE DEV [USING FUNCTION BASED VIEWS INSTEAD OF CLASS/GENERIC BASED VIEWS]------------------------------------#
# urlpatterns = [
#     path("admin/", admin.site.urls),
#     path("",landing_page,name="landing_page"),
#     path("leads/",include("leads.urls",namespace="leads"))
# ]
#------------------------------------/SECOND PHASE DEV [USING FUNCTION BASED VIEWS INSTEAD OF CLASS/GENERIC BASED VIEWS]------------------------------------#