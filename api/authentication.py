from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import Company

class CompanyAPIKeyAuthentication(BaseAuthentication):
    """Authenticate a company by its server-issued X-API-Key header."""
    def authenticate(self, request):
        key = request.headers.get("X-API-Key")
        if key is None:
            return None
        if not key:
            raise AuthenticationFailed("Invalid API key.")
        try:
            company = Company.objects.select_related("user").get(api_key=key)
        except Company.DoesNotExist:
            raise AuthenticationFailed("Invalid API key.")
        if not company.user.is_active:
            raise AuthenticationFailed("User is inactive.")
        return company.user, company

    def authenticate_header(self, request):
        return "X-API-Key"
