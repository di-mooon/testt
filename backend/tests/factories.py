from datetime import timedelta

from django.utils import timezone

from polls.models import Character, Poll, Vote


def create_character(**kwargs):
    defaults = {
        'last_name': 'Иванов',
        'first_name': 'Иван',
        'patronymic': 'Иванович',
        'age': 30,
        'bio': 'Краткая биография',
    }
    defaults.update(kwargs)
    return Character.objects.create(**defaults)


def create_poll(characters=(), start_offset_hours=-1, end_offset_hours=1, **kwargs):
    now = timezone.now()
    defaults = {
        'title': 'Тестовое голосование',
        'start_date': now + timedelta(hours=start_offset_hours),
        'end_date': now + timedelta(hours=end_offset_hours),
    }
    defaults.update(kwargs)
    poll = Poll.objects.create(**defaults)
    if characters:
        poll.characters.set(characters)
    return poll


def add_votes(poll, character, count, ip_prefix='10.0'):
    votes = [
        Vote(
            poll=poll,
            character=character,
            voter_ip=f'{ip_prefix}.{i // 256}.{i % 256}',
            voter_fingerprint=f'fp-{poll.pk}-{ip_prefix}-{i}',
        )
        for i in range(count)
    ]
    Vote.objects.bulk_create(votes)


def get_with_status(poll, now=None):
    return Poll.objects.with_status(now=now).get(pk=poll.pk)
