from django.db.models import Count
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from core.mixins import GetSerializerClassMixin
from polls import services
from polls.exceptions import PollNotFinishedError
from polls.models import POLL_STATUS_ACTIVE, POLL_STATUS_FINISHED, Poll
from polls.serializers import (
    CharacterWithVotesSerializer,
    PollDetailSerializer,
    PollListSerializer,
    VoteCreateSerializer,
)
from polls.constants import VOTER_TOKEN_COOKIE, VOTER_TOKEN_MAX_AGE, VOTER_TOKEN_SALT
from polls.utils import generate_voter_token, get_client_fingerprint, get_client_ip, get_voter_token


@extend_schema(tags=['Polls'])
class PollViewSet(GetSerializerClassMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = PollListSerializer
    serializer_class_by_action = {
        'retrieve': PollDetailSerializer,
        'characters': CharacterWithVotesSerializer,
        'winners': CharacterWithVotesSerializer,
        'vote': VoteCreateSerializer,
    }
    throttle_scope = 'vote'
    lookup_value_regex = '[0-9]+'

    def get_queryset(self):
        queryset = Poll.objects.with_status().order_by('-start_date', '-id')
        if self.action == 'retrieve':
            queryset = queryset.annotate(total_votes=Count('votes'))
        if self.action == 'list':
            status_param = self.request.query_params.get('status')
            if status_param == POLL_STATUS_ACTIVE:
                queryset = queryset.filter(is_active=True)
            elif status_param == POLL_STATUS_FINISHED:
                queryset = queryset.filter(is_finished=True)
        return queryset

    @extend_schema(
        description='Список голосований. Фильтр по статусу: ?status=active | ?status=finished',
        parameters=[OpenApiParameter('status', str, enum=[POLL_STATUS_ACTIVE, POLL_STATUS_FINISHED])],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(description='Участники голосования с текущим количеством голосов')
    @action(detail=True, methods=['GET'])
    def characters(self, request, pk=None):
        poll = self.get_object()
        characters = services.get_characters_with_votes(poll)
        return Response(self.get_serializer(characters, many=True).data)

    @extend_schema(description='Победители завершённого голосования (при ничьей — несколько)')
    @action(detail=True, methods=['GET'])
    def winners(self, request, pk=None):
        poll = self.get_object()
        if not poll.is_finished:
            raise PollNotFinishedError()
        winners = services.get_winners(poll)
        return Response(self.get_serializer(winners, many=True).data)

    @extend_schema(
        description='Отдать голос за персонажа.',
        responses={status.HTTP_201_CREATED: None},
    )
    @action(detail=True, methods=['POST'], throttle_classes=[ScopedRateThrottle])
    def vote(self, request, pk=None):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        voter_token = get_voter_token(request) or generate_voter_token()
        services.cast_vote(
            poll_id=pk,
            character_id=serializer.validated_data['character'],
            voter_ip=get_client_ip(request),
            voter_fingerprint=get_client_fingerprint(request),
            voter_token=voter_token,
        )
        response = Response({'detail': 'Голос учтён'}, status=status.HTTP_201_CREATED)
        response.set_signed_cookie(
            VOTER_TOKEN_COOKIE,
            voter_token,
            salt=VOTER_TOKEN_SALT,
            max_age=VOTER_TOKEN_MAX_AGE,
            httponly=True,
            samesite='Lax',
        )
        return response
