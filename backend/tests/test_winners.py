import pytest
from rest_framework.test import APIClient

from tests.factories import add_votes, create_character, create_poll

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


def winners_url(poll):
    return f'/api/polls/{poll.pk}/winners/'


class TestWinners:
    def test_active_poll_returns_409(self, client):
        poll = create_poll()
        response = client.get(winners_url(poll))
        assert response.status_code == 409

    def test_single_winner(self, client):
        first = create_character(last_name='Иванов')
        second = create_character(last_name='Петров')
        poll = create_poll(characters=[first, second], start_offset_hours=-2, end_offset_hours=-1)
        add_votes(poll, first, 3, ip_prefix='10.1')
        add_votes(poll, second, 1, ip_prefix='10.2')

        response = client.get(winners_url(poll))

        assert response.status_code == 200
        assert [winner['id'] for winner in response.data] == [first.pk]
        assert response.data[0]['votes_count'] == 3

    def test_tie_returns_all_leaders(self, client):
        first = create_character(last_name='Иванов')
        second = create_character(last_name='Петров')
        poll = create_poll(characters=[first, second], start_offset_hours=-2, end_offset_hours=-1)
        add_votes(poll, first, 2, ip_prefix='10.1')
        add_votes(poll, second, 2, ip_prefix='10.2')

        response = client.get(winners_url(poll))

        assert {winner['id'] for winner in response.data} == {first.pk, second.pk}

    def test_no_votes_means_no_winners(self, client):
        poll = create_poll(characters=[create_character()], start_offset_hours=-2, end_offset_hours=-1)
        response = client.get(winners_url(poll))
        assert response.data == []

    def test_early_finished_poll_has_winners_before_end_date(self, client):
        character = create_character()
        poll = create_poll(characters=[character], early_finish_votes=2)
        add_votes(poll, character, 2)

        response = client.get(winners_url(poll))

        assert response.status_code == 200
        assert [winner['id'] for winner in response.data] == [character.pk]
