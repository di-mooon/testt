import pytest
from rest_framework.test import APIClient

from tests.factories import add_votes, create_character, create_poll

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


class TestStatusEndpoint:
    def test_healthcheck(self, client):
        response = client.get('/api/status/')
        assert response.status_code == 200


class TestPollList:
    def test_list_returns_polls_with_status(self, client):
        create_poll(title='Активное')
        create_poll(title='Завершённое', start_offset_hours=-2, end_offset_hours=-1)

        response = client.get('/api/polls/')

        assert response.status_code == 200
        statuses = {poll['title']: poll['status'] for poll in response.data['results']}
        assert statuses == {'Активное': 'active', 'Завершённое': 'finished'}

    def test_filter_by_status(self, client):
        active = create_poll(title='Активное')
        create_poll(title='Завершённое', start_offset_hours=-2, end_offset_hours=-1)

        response = client.get('/api/polls/', {'status': 'active'})

        assert [poll['id'] for poll in response.data['results']] == [active.pk]

    def test_filter_finished(self, client):
        create_poll(title='Активное')
        finished = create_poll(title='Завершённое', start_offset_hours=-2, end_offset_hours=-1)

        response = client.get('/api/polls/', {'status': 'finished'})

        assert [poll['id'] for poll in response.data['results']] == [finished.pk]


class TestPollDetail:
    def test_detail_contains_characters_with_votes(self, client):
        first = create_character(last_name='Иванов')
        second = create_character(last_name='Петров')
        poll = create_poll(characters=[first, second])
        add_votes(poll, first, 2, ip_prefix='10.1')

        response = client.get(f'/api/polls/{poll.pk}/')

        assert response.status_code == 200
        assert response.data['total_votes'] == 2
        votes_by_id = {char['id']: char['votes_count'] for char in response.data['characters']}
        assert votes_by_id == {first.pk: 2, second.pk: 0}

    def test_unknown_poll_returns_404(self, client):
        response = client.get('/api/polls/999999/')
        assert response.status_code == 404


class TestPollCharacters:
    def test_characters_sorted_by_votes(self, client):
        first = create_character(last_name='Иванов')
        second = create_character(last_name='Петров')
        poll = create_poll(characters=[first, second])
        add_votes(poll, second, 3, ip_prefix='10.2')

        response = client.get(f'/api/polls/{poll.pk}/characters/')

        assert response.status_code == 200
        assert [char['id'] for char in response.data] == [second.pk, first.pk]
        assert response.data[0]['votes_count'] == 3
