import hashlib
import uuid

from django.core.signing import BadSignature

from polls.constants import VOTER_TOKEN_COOKIE, VOTER_TOKEN_SALT

FINGERPRINT_HEADERS = (
    'HTTP_USER_AGENT',
    'HTTP_ACCEPT',
    'HTTP_ACCEPT_LANGUAGE',
    'HTTP_ACCEPT_ENCODING',
    'HTTP_SEC_CH_UA',
    'HTTP_SEC_CH_UA_PLATFORM',
    'HTTP_SEC_CH_UA_MOBILE',
)


def get_client_ip(request):
    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def get_client_fingerprint(request):
    parts = [get_client_ip(request) or '']
    parts.extend(request.META.get(header, '') for header in FINGERPRINT_HEADERS)
    return hashlib.sha256('|'.join(parts).encode()).hexdigest()


def get_voter_token(request):
    try:
        return request.get_signed_cookie(VOTER_TOKEN_COOKIE, salt=VOTER_TOKEN_SALT)
    except (KeyError, BadSignature):
        return None


def generate_voter_token():
    return uuid.uuid4().hex
