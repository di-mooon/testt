import pytest

from polls.models import Poll
from tests.factories import add_votes, create_character, create_poll, get_with_status

pytestmark = pytest.mark.django_db


class TestPollStatus:
    def test_scheduled(self):
        poll = create_poll(start_offset_hours=1, end_offset_hours=2)
        annotated = get_with_status(poll)
        assert annotated.status == 'scheduled'

    def test_active_inside_window(self):
        poll = create_poll(start_offset_hours=-1, end_offset_hours=1)
        assert get_with_status(poll).status == 'active'

    def test_finished_after_end_date(self):
        poll = create_poll(start_offset_hours=-2, end_offset_hours=-1)
        assert get_with_status(poll).status == 'finished'

    def test_start_boundary_is_exclusive(self):
        poll = create_poll()
        assert get_with_status(poll, now=poll.start_date).status == 'scheduled'

    def test_end_boundary_is_inclusive(self):
        poll = create_poll()
        assert get_with_status(poll, now=poll.end_date).status == 'active'


class TestEarlyFinish:
    def test_threshold_reached_finishes_poll(self):
        character = create_character()
        poll = create_poll(characters=[character], early_finish_votes=3)
        add_votes(poll, character, 3)

        annotated = get_with_status(poll)
        assert annotated.status == 'finished'
        assert annotated.is_active is False

    def test_threshold_not_reached_keeps_poll_active(self):
        character = create_character()
        poll = create_poll(characters=[character], early_finish_votes=3)
        add_votes(poll, character, 2)

        assert get_with_status(poll).status == 'active'

    def test_votes_do_not_finish_poll_without_threshold(self):
        character = create_character()
        poll = create_poll(characters=[character], early_finish_votes=None)
        add_votes(poll, character, 50)

        assert get_with_status(poll).status == 'active'

    def test_threshold_counts_single_character_not_total(self):
        first = create_character()
        second = create_character(last_name='Петров')
        poll = create_poll(characters=[first, second], early_finish_votes=3)
        add_votes(poll, first, 2, ip_prefix='10.1')
        add_votes(poll, second, 2, ip_prefix='10.2')

        assert get_with_status(poll).status == 'active'

    def test_filtering_by_annotations(self):
        active = create_poll()
        finished = create_poll(start_offset_hours=-2, end_offset_hours=-1)

        active_ids = set(Poll.objects.with_status().filter(is_active=True).values_list('id', flat=True))
        finished_ids = set(Poll.objects.with_status().filter(is_finished=True).values_list('id', flat=True))

        assert active_ids == {active.pk}
        assert finished_ids == {finished.pk}
