from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


class SessionJWT(JWTAuthentication):
    def authenticate(self, request):
        SessionAuthentication().enforce_csrf(request)
        raw = request.COOKIES.get("access")
        if not raw:
            return None
        token = self.get_validated_token(raw)
        user = self.get_user(token)
        if (
            user.epoch != token.get("epoch")
            or user.role.company_id != user.company_id
            or not user.company.active
        ):
            raise AuthenticationFailed()
        return user, token
