from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone

from polls.models import Poll, Vote
from tests.factories import create_character, create_poll

pytestmark = pytest.mark.django_db


class TestPollConstraints:
    def test_end_date_must_be_after_start_date(self):
        now = timezone.now()
        with pytest.raises(IntegrityError):
            create_poll(start_date=now, end_date=now - timedelta(hours=1))

    def test_end_date_equal_start_date_rejected(self):
        now = timezone.now()
        with pytest.raises(IntegrityError):
            create_poll(start_date=now, end_date=now)

    def test_clean_gives_friendly_error_for_admin_forms(self):
        now = timezone.now()
        poll = Poll(title='Кривое', start_date=now, end_date=now - timedelta(hours=1))

        with pytest.raises(ValidationError) as exc_info:
            poll.clean()

        assert 'end_date' in exc_info.value.error_dict


class TestVoteConstraints:
    def test_second_vote_with_same_fingerprint_rejected_by_db(self):
        character = create_character()
        poll = create_poll(characters=[character])
        Vote.objects.create(poll=poll, character=character, voter_ip='1.2.3.4', voter_fingerprint='fp-1')

        with pytest.raises(IntegrityError):
            Vote.objects.create(poll=poll, character=character, voter_ip='1.2.3.4', voter_fingerprint='fp-1')

    def test_same_ip_with_different_fingerprints_allowed(self):
        character = create_character()
        poll = create_poll(characters=[character])

        Vote.objects.create(poll=poll, character=character, voter_ip='1.2.3.4', voter_fingerprint='fp-1')
        Vote.objects.create(poll=poll, character=character, voter_ip='1.2.3.4', voter_fingerprint='fp-2')

        assert Vote.objects.count() == 2

    def test_same_fingerprint_can_vote_in_different_polls(self):
        character = create_character()
        first_poll = create_poll(characters=[character])
        second_poll = create_poll(characters=[character])

        Vote.objects.create(poll=first_poll, character=character, voter_ip='1.2.3.4', voter_fingerprint='fp-1')
        Vote.objects.create(poll=second_poll, character=character, voter_ip='1.2.3.4', voter_fingerprint='fp-1')

        assert Vote.objects.count() == 2


class TestCharacter:
    def test_full_name(self):
        character = create_character(last_name='Петров', first_name='Пётр', patronymic='')
        assert character.full_name == 'Петров Пётр'
