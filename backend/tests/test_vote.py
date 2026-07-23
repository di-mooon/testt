import pytest
from rest_framework.test import APIClient

from polls.models import Vote
from tests.factories import create_character, create_poll

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


def vote_url(poll):
    return f'/api/polls/{poll.pk}/vote/'


class TestVote:
    def test_successful_vote(self, client):
        character = create_character()
        poll = create_poll(characters=[character])

        response = client.post(vote_url(poll), {'character': character.pk})

        assert response.status_code == 201
        vote = Vote.objects.get()
        assert vote.character == character
        assert vote.poll == poll

    def test_duplicate_vote_with_same_fingerprint_returns_409(self, client):
        character = create_character()
        poll = create_poll(characters=[character])

        first = client.post(vote_url(poll), {'character': character.pk})
        second = client.post(vote_url(poll), {'character': character.pk})

        assert first.status_code == 201
        assert second.status_code == 409
        assert Vote.objects.count() == 1

    def test_same_ip_with_different_user_agents_are_counted(self):
        character = create_character()
        poll = create_poll(characters=[character])

        first = APIClient().post(vote_url(poll), {'character': character.pk}, HTTP_USER_AGENT='Firefox/128.0')
        second = APIClient().post(vote_url(poll), {'character': character.pk}, HTTP_USER_AGENT='Chrome/126.0')

        assert first.status_code == 201
        assert second.status_code == 201
        assert Vote.objects.count() == 2

    def test_voter_cookie_blocks_vote_even_if_headers_change(self, client):
        character = create_character()
        poll = create_poll(characters=[character])

        first = client.post(vote_url(poll), {'character': character.pk}, HTTP_USER_AGENT='Firefox/128.0')
        second = client.post(
            vote_url(poll),
            {'character': character.pk},
            HTTP_USER_AGENT='Chrome/126.0',
            REMOTE_ADDR='8.8.8.8',
        )

        assert first.status_code == 201
        assert second.status_code == 409
        assert Vote.objects.count() == 1

    def test_cleared_cookie_still_blocked_by_fingerprint(self, client):
        character = create_character()
        poll = create_poll(characters=[character])

        first = client.post(vote_url(poll), {'character': character.pk})
        client.cookies.clear()
        second = client.post(vote_url(poll), {'character': character.pk})

        assert first.status_code == 201
        assert second.status_code == 409

    def test_forged_cookie_signature_is_ignored(self, client):
        character = create_character()
        poll = create_poll(characters=[character])
        client.cookies['voter_token'] = 'forged-value-without-signature'

        response = client.post(vote_url(poll), {'character': character.pk})

        assert response.status_code == 201

    def test_votes_from_different_ips_are_counted(self):
        character = create_character()
        poll = create_poll(characters=[character])

        first = APIClient().post(vote_url(poll), {'character': character.pk}, REMOTE_ADDR='1.1.1.1')
        second = APIClient().post(vote_url(poll), {'character': character.pk}, REMOTE_ADDR='2.2.2.2')

        assert first.status_code == 201
        assert second.status_code == 201
        assert Vote.objects.count() == 2

    def test_client_ip_taken_from_x_forwarded_for(self, client):
        character = create_character()
        poll = create_poll(characters=[character])

        client.post(vote_url(poll), {'character': character.pk}, HTTP_X_FORWARDED_FOR='9.9.9.9, 172.18.0.1')

        assert Vote.objects.get().voter_ip == '9.9.9.9'

    def test_vote_on_scheduled_poll_returns_409(self, client):
        character = create_character()
        poll = create_poll(characters=[character], start_offset_hours=1, end_offset_hours=2)

        response = client.post(vote_url(poll), {'character': character.pk})

        assert response.status_code == 409
        assert Vote.objects.count() == 0

    def test_vote_on_finished_poll_returns_409(self, client):
        character = create_character()
        poll = create_poll(characters=[character], start_offset_hours=-2, end_offset_hours=-1)

        response = client.post(vote_url(poll), {'character': character.pk})

        assert response.status_code == 409

    def test_vote_for_character_not_in_poll_returns_400(self, client):
        character = create_character()
        outsider = create_character(last_name='Чужой')
        poll = create_poll(characters=[character])

        response = client.post(vote_url(poll), {'character': outsider.pk})

        assert response.status_code == 400
        assert Vote.objects.count() == 0

    def test_vote_without_character_returns_400(self, client):
        poll = create_poll()
        response = client.post(vote_url(poll), {})
        assert response.status_code == 400

    def test_vote_on_unknown_poll_returns_404(self, client):
        response = client.post('/api/polls/999999/vote/', {'character': 1})
        assert response.status_code == 404

    def test_non_numeric_poll_pk_returns_404(self, client):
        response = client.post('/api/polls/abc/vote/', {'character': 1})
        assert response.status_code == 404


class TestEarlyFinish:
    def test_poll_closes_when_threshold_reached(self, client):
        character = create_character()
        poll = create_poll(characters=[character], early_finish_votes=2)

        APIClient().post(vote_url(poll), {'character': character.pk}, REMOTE_ADDR='1.1.1.1')
        APIClient().post(vote_url(poll), {'character': character.pk}, REMOTE_ADDR='2.2.2.2')
        third = APIClient().post(vote_url(poll), {'character': character.pk}, REMOTE_ADDR='3.3.3.3')

        assert third.status_code == 409
        assert Vote.objects.count() == 2

        response = client.get('/api/polls/', {'status': 'finished'})
        assert [poll_data['id'] for poll_data in response.data['results']] == [poll.pk]
