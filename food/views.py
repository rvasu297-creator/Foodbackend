
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth import login
from django.db import transaction
from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status

from .models import FoodItem, Favourite, Order, OrderItem
from .serializers import (
    FoodItemSerializer,
    RegisterSerializer,
    OrderSerializer
)


# Generate JWT Tokens
def get_tokens(user):
    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token)
    }


# Admin Dashboard
def admin_dashboard(request):

    if not request.user.is_authenticated:
        return redirect("/admin/login/?next=/dashboard/")

    if not request.user.is_staff:
        return HttpResponseForbidden("Admin access only.")

    edit_id = request.GET.get("edit")
    edit_food = None

    if edit_id:
        edit_food = get_object_or_404(FoodItem, id=edit_id)

    if request.method == "POST":

        food_id = request.POST.get("food_id")

        name = request.POST.get("name")
        category = request.POST.get("category")
        price = request.POST.get("price")
        description = request.POST.get("description")
        image = request.FILES.get("image")

        if food_id:

            food = get_object_or_404(FoodItem, id=food_id)

            food.name = name
            food.category = category
            food.price = price
            food.description = description

            if image:
                food.image = image

            food.save()

        else:

            FoodItem.objects.create(
                name=name,
                category=category,
                price=price,
                description=description,
                image=image
            )

        return redirect("admin_dashboard")

    foods = FoodItem.objects.all().order_by("-id")

    return render(
        request,
        "admin_dashboard.html",
        {
            "foods": foods,
            "edit_food": edit_food
        }
    )


# Dashboard Delete
def delete_food(request, food_id):

    if not request.user.is_authenticated:
        return redirect("/admin/login/?next=/dashboard/")

    if not request.user.is_staff:
        return HttpResponseForbidden("Admin access only.")

    if request.method == "POST":

        food = get_object_or_404(FoodItem, id=food_id)
        food.delete()

    return redirect("admin_dashboard")


# User Signup API
class RegisterAPI(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():

            user = serializer.save()

            return Response(
                {
                    "message": "Registration successful",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email
                    }
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# User Login API
class UserLoginAPI(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get("email")
        password = request.data.get("password")

        account = User.objects.filter(
            email__iexact=email
        ).first()

        if account is None:
            return Response(
                {"message": "Email not found"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user = authenticate(
            username=account.username,
            password=password
        )

        if user is None:
            return Response(
                {"message": "Invalid password"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if user.is_staff:
            return Response(
                {"message": "Please use admin login"},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response(
            {
                "message": "User login successful",
                "role": "user",
                "username": user.username,
                "tokens": get_tokens(user)
            },
            status=status.HTTP_200_OK
        )


# Admin Login API
class AdminLoginAPI(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get("email")
        password = request.data.get("password")

        account = User.objects.filter(
            email__iexact=email
        ).first()

        if account is None:
            return Response(
                {"message": "Admin email not found"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user = authenticate(
            username=account.username,
            password=password
        )

        if user is None:
            return Response(
                {"message": "Invalid password"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_staff:
            return Response(
                {"message": "Admin access denied"},
                status=status.HTTP_403_FORBIDDEN
            )
        login(request._request, user)

        return Response(
            {
                "message": "Admin login successful",
                "role": "admin",
                "username": user.username,
                "tokens": get_tokens(user)
            },
            status=status.HTTP_200_OK
        )


# Get Food API
class FoodAPI(APIView):

    permission_classes = [AllowAny]

    def get(self, request):

        category = request.GET.get("category")

        foods = FoodItem.objects.filter(
            is_available=True
        )

        if category:
            foods = foods.filter(
                category__iexact=category
            )

        serializer = FoodItemSerializer(
            foods,
            many=True,
            context={"request": request}
        )

        return Response(serializer.data)


# Admin Add Food API
class AddFoodAPI(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        if not request.user.is_staff:
            return Response(
                {"message": "Only admin can add food"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = FoodItemSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response(
                {
                    "message": "Food added successfully",
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# Admin Update and Delete Food API
class FoodManageAPI(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request, food_id):

        if not request.user.is_staff:
            return Response(
                {"message": "Only admin can update food"},
                status=status.HTTP_403_FORBIDDEN
            )

        food = get_object_or_404(FoodItem, id=food_id)

        serializer = FoodItemSerializer(
            food,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response(
                {
                    "message": "Food updated successfully",
                    "data": serializer.data
                }
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, food_id):

        if not request.user.is_staff:
            return Response(
                {"message": "Only admin can delete food"},
                status=status.HTTP_403_FORBIDDEN
            )

        food = get_object_or_404(FoodItem, id=food_id)
        food.delete()

        return Response(
            {"message": "Food deleted successfully"},
            status=status.HTTP_200_OK
        )


# User Favourite API
class FavouriteAPI(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        favourites = Favourite.objects.filter(
            user=request.user
        ).select_related("food")

        foods = [item.food for item in favourites]

        serializer = FoodItemSerializer(
            foods,
            many=True,
            context={"request": request}
        )

        return Response(serializer.data)

    def post(self, request):

        food_id = request.data.get("food_id")

        if not food_id:
            return Response(
                {"message": "Food ID is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        food = get_object_or_404(
            FoodItem,
            id=food_id,
            is_available=True
        )

        favourite, created = Favourite.objects.get_or_create(
            user=request.user,
            food=food
        )

        return Response(
            {
                "message": "Favourite added successfully",
                "is_favourite": True
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            )
        )

    def delete(self, request):

        food_id = request.data.get("food_id")

        if not food_id:
            return Response(
                {"message": "Food ID is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        deleted, _ = Favourite.objects.filter(
            user=request.user,
            food_id=food_id
        ).delete()

        if not deleted:
            return Response(
                {"message": "Favourite not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "message": "Favourite removed successfully",
                "is_favourite": False
            },
            status=status.HTTP_200_OK
        )


# Place Order API
class PlaceOrderAPI(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        data = request.data
        items = data.get("items", [])

        required_fields = [
            "name",
            "phone",
            "email",
            "street",
            "city",
            "pincode",
            "payment_method"
        ]

        for field in required_fields:
            if not data.get(field):
                return Response(
                    {"message": f"{field} is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        if not isinstance(items, list) or not items:
            return Response(
                {"message": "Your cart is empty"},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment_method = data.get("payment_method")

        if payment_method not in ["cod", "upi", "card"]:
            return Response(
                {"message": "Invalid payment method"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            with transaction.atomic():

                subtotal = Decimal("0.00")
                order_items = []

                for item in items:

                    food_id = item.get("food_id")
                    quantity = int(item.get("quantity", 0))

                    if not food_id or quantity <= 0:
                        return Response(
                            {"message": "Invalid food details"},
                            status=status.HTTP_400_BAD_REQUEST
                        )

                    food = get_object_or_404(
                        FoodItem,
                        id=food_id,
                        is_available=True
                    )

                    price = food.price
                    subtotal += price * quantity

                    image_url = ""

                    if food.image:
                        image_url = request.build_absolute_uri(
                            food.image.url
                        )

                    order_items.append({
                        "food": food,
                        "food_name": food.name,
                        "food_image": image_url,
                        "price": price,
                        "quantity": quantity
                    })

                delivery_fee = Decimal("40.00")
                total = subtotal + delivery_fee

                order = Order.objects.create(
                    user=request.user,
                    name=data["name"],
                    phone=data["phone"],
                    email=data["email"],
                    street=data["street"],
                    city=data["city"],
                    pincode=data["pincode"],
                    payment_method=payment_method,
                    subtotal=subtotal,
                    delivery_fee=delivery_fee,
                    total=total
                )

                for item in order_items:
                    OrderItem.objects.create(
                        order=order,
                        **item
                    )

                serializer = OrderSerializer(order)

                return Response(
                    {
                        "message": "Order placed successfully",
                        "order": serializer.data
                    },
                    status=status.HTTP_201_CREATED
                )

        except (ValueError, TypeError, AttributeError):
            return Response(
                {"message": "Invalid order details"},
                status=status.HTTP_400_BAD_REQUEST
            )


# My Orders API
class MyOrdersAPI(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        orders = Order.objects.filter(
            user=request.user
        ).prefetch_related("items").order_by("-created_at")

        serializer = OrderSerializer(
            orders,
            many=True
        )

        return Response(serializer.data)
