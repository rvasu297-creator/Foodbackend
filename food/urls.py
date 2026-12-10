
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import *

urlpatterns = [
    path('dashboard/', admin_dashboard, name='admin_dashboard'),
    path('delete-food/<int:food_id>/', delete_food, name='delete_food'),

    path('api/foods/', FoodAPI.as_view(), name='food_api'),
    path('api/add-food/', AddFoodAPI.as_view(), name='add_food_api'),
    path('api/manage-food/<int:food_id>/', FoodManageAPI.as_view(), name='manage_food_api'),

    path('api/signup/', RegisterAPI.as_view(), name='signup'),
    path('api/user-login/', UserLoginAPI.as_view(), name='user_login'),
    path('api/admin-login/', AdminLoginAPI.as_view(), name='admin_login'),
    path("admin-logout/", admin_logout, name="admin_logout"),

    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('api/favourites/', FavouriteAPI.as_view(), name='favourites'),

    path('api/place-order/', PlaceOrderAPI.as_view(), name='place_order'),
    path('api/my-orders/', MyOrdersAPI.as_view(), name='my_orders'),
]
