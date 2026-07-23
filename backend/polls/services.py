import logging

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.generics import get_object_or_404

from polls.exceptions import AlreadyVotedError, CharacterNotInPollError, PollNotActiveError
from polls.models import Poll, Vote

logger = logging.getLogger(__name__)


def cast_vote(poll_id, character_id, voter_ip, voter_fingerprint, voter_token):
    with transaction.atomic():
        poll = get_object_or_404(Poll.objects.select_for_update(), pk=poll_id)
        now = timezone.now()
        if not poll.start_date < now <= poll.end_date:
            raise PollNotActiveError()
        if poll.early_finish_votes and early_finish_reached(poll):
            raise PollNotActiveError()
        if not poll.characters.filter(pk=character_id).exists():
            raise CharacterNotInPollError()

        duplicate = Q(voter_fingerprint=voter_fingerprint)
        if voter_token:
            duplicate |= Q(voter_token=voter_token)
        if Vote.objects.filter(poll=poll).filter(duplicate).exists():
            raise AlreadyVotedError()

        try:
            return Vote.objects.create(
                poll=poll,
                character_id=character_id,
                voter_ip=voter_ip,
                voter_fingerprint=voter_fingerprint,
                voter_token=voter_token or '',
            )
        except IntegrityError:
            raise AlreadyVotedError()


def early_finish_reached(poll):
    return (
        Vote.objects.filter(poll=poll)
        .values('character')
        .annotate(votes_count=Count('id'))
        .filter(votes_count__gte=poll.early_finish_votes)
        .exists()
    )


def get_characters_with_votes(poll):
    return (
        poll.characters
        .annotate(votes_count=Count('votes', filter=Q(votes__poll=poll)))
        .order_by('-votes_count', 'last_name', 'first_name')
    )


def get_winners(poll):
    characters = list(get_characters_with_votes(poll))
    if not characters:
        return []
    max_votes = characters[0].votes_count
    if max_votes == 0:
        return []
    return [character for character in characters if character.votes_count == max_votes]
