import pytest
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from tests.factories import create_character, create_poll

pytestmark = pytest.mark.django_db


class TestVoteThrottle:
    def test_vote_throttled_by_ip(self, monkeypatch):
        monkeypatch.setattr(ScopedRateThrottle, 'THROTTLE_RATES', {'vote': '2/min'})
        character = create_character()
        poll = create_poll(characters=[character])

        responses = [
            APIClient().post(f'/api/polls/{poll.pk}/vote/', {'character': character.pk})
            for _ in range(3)
        ]

        assert [response.status_code for response in responses] == [201, 409, 429]

    def test_read_endpoints_not_throttled(self, monkeypatch):
        monkeypatch.setattr(ScopedRateThrottle, 'THROTTLE_RATES', {'vote': '1/min'})
        poll = create_poll()
        client = APIClient()

        responses = [client.get('/api/polls/') for _ in range(5)]
        detail = client.get(f'/api/polls/{poll.pk}/')

        assert all(response.status_code == 200 for response in responses)
        assert detail.status_code == 200
