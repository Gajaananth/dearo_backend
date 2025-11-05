from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OfficerViewSet, CustomerViewSet, VisitViewSet, DashboardView, CustomTokenObtainPairView
from rest_framework_simplejwt.views import TokenRefreshView

# Create a router and register your viewsets
router = DefaultRouter()
router.register(r'officers', OfficerViewSet, basename='officer')
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'visits', VisitViewSet, basename='visit')

# Define URL patterns
urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),

    # 🔹 JWT Authentication URLs
    path('token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
