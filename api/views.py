from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from .authentication import CompanyAPIKeyAuthentication
from .models import Company, KBEntry, QueryLog
from .permissions import IsAdminUser
from .serializers import RegistrationSerializer, LoginSerializer, QuerySerializer, KBEntrySerializer

def access_token(user):
    return str(RefreshToken.for_user(user).access_token)

class RegisterView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=data["username"], password=data["password"], email=data["email"],
                )
                company = user.company
                company.company_name = data["company_name"]
                company.save(update_fields=["company_name"])
                token = access_token(user)
        except IntegrityError:
            if User.objects.filter(username=data["username"]).exists():
                return Response({"username": ["Username already exists."]}, status=status.HTTP_400_BAD_REQUEST)
            raise
        return Response({
            "username": user.username, "company_name": company.company_name,
            "api_key": company.api_key, "access": token,
        }, status=status.HTTP_201_CREATED)

class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            return Response({"detail": "Invalid username or password."}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            company = user.company
        except Company.DoesNotExist:
            return Response({"detail": "Company profile unavailable."}, status=status.HTTP_401_UNAUTHORIZED)
        return Response({"access": access_token(user), "company_name": company.company_name, "api_key": company.api_key})

class QueryView(APIView):
    authentication_classes = [JWTAuthentication, CompanyAPIKeyAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = QuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        search = serializer.validated_data["search"]
        try:
            company = request.user.company
        except Company.DoesNotExist:
            return Response({"detail": "Company profile unavailable."}, status=status.HTTP_403_FORBIDDEN)
        with transaction.atomic():
            entries = KBEntry.objects.filter(Q(question__icontains=search) | Q(answer__icontains=search)).order_by("id")
            results = list(entries)
            count = len(results)
            QueryLog.objects.create(company=company, search_term=search, results_count=count)
            payload = KBEntrySerializer(results, many=True).data
        return Response({"search": search, "count": count, "results": payload})

class UsageSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        total = QueryLog.objects.aggregate(total=Count("id"))["total"]
        active = QueryLog.objects.values("company").distinct().count()
        top = list(QueryLog.objects.values("search_term").annotate(count=Count("id")).order_by("-count", "search_term")[:5])
        return Response({"total_queries": total, "active_companies": active, "top_search_terms": top})
