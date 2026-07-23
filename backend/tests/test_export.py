import io
from unittest import mock

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.test import RequestFactory
from django.utils import timezone
from openpyxl import load_workbook

from polls.admin import PollAdmin
from polls.exports import build_results_workbook, workbook_to_bytes
from polls.models import Poll
from polls.tasks import export_poll_results
from tests.factories import add_votes, create_character, create_poll

pytestmark = pytest.mark.django_db


def _polls_with_status(*polls):
    return list(Poll.objects.with_status().filter(pk__in=[poll.pk for poll in polls]))


class TestWorkbook:
    def test_workbook_contains_results_and_winner_mark(self):
        first = create_character(last_name='Иванов')
        second = create_character(last_name='Петров')
        poll = create_poll(characters=[first, second], start_offset_hours=-2, end_offset_hours=-1)
        add_votes(poll, first, 3, ip_prefix='10.1')
        add_votes(poll, second, 1, ip_prefix='10.2')

        workbook = load_workbook(io.BytesIO(workbook_to_bytes(build_results_workbook(_polls_with_status(poll)))))

        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        results = {row[0]: (row[1], row[2]) for row in rows[6:]}
        assert results[first.full_name] == (3, 'Да')
        assert results[second.full_name] == (1, None)

    def test_sheet_title_sanitized(self):
        poll = create_poll(title='Опрос [весна/лето]: *важный*? Да' * 3)
        workbook = build_results_workbook(_polls_with_status(poll))
        assert len(workbook.sheetnames[0]) <= 31

    def test_dates_rendered_in_local_timezone(self):
        poll = create_poll()
        workbook = build_results_workbook(_polls_with_status(poll))
        rows = list(workbook.active.iter_rows(values_only=True))
        assert rows[1][1] == timezone.localtime(poll.start_date).strftime('%Y-%m-%d %H:%M')
        assert rows[2][1] == timezone.localtime(poll.end_date).strftime('%Y-%m-%d %H:%M')

    def test_status_row_matches_poll_state(self):
        character = create_character()
        scheduled = create_poll(title='Будущее', start_offset_hours=1, end_offset_hours=2)
        active = create_poll(title='Идущее')
        finished = create_poll(title='Прошедшее', start_offset_hours=-2, end_offset_hours=-1)
        early_finished = create_poll(title='Досрочное', characters=[character], early_finish_votes=1)
        add_votes(early_finished, character, 1)

        workbook = build_results_workbook(_polls_with_status(scheduled, active, finished, early_finished))

        statuses = {sheet.cell(row=1, column=1).value: sheet.cell(row=4, column=2).value for sheet in workbook}
        assert statuses[scheduled.title] == 'Запланировано'
        assert statuses[active.title] == 'Активно'
        assert statuses[finished.title] == 'Завершено'
        assert statuses[early_finished.title] == 'Завершено'


class TestExportTask:
    def test_task_sends_email_with_attachment(self, settings, admin_user):
        settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
        character = create_character()
        poll = create_poll(characters=[character], start_offset_hours=-2, end_offset_hours=-1)
        add_votes(poll, character, 2)

        export_poll_results([poll.pk], admin_user.pk)

        assert len(mail.outbox) == 1
        email = mail.outbox[0]
        assert email.to == [admin_user.email]
        filename, content, _content_type = email.attachments[0]
        assert filename.endswith('.xlsx')
        workbook = load_workbook(io.BytesIO(content))
        assert len(workbook.sheetnames) == 1

    def test_task_skips_user_without_email(self, settings, django_user_model):
        settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
        user = django_user_model.objects.create_user(username='noemail', password='x')
        poll = create_poll()

        export_poll_results([poll.pk], user.pk)

        assert mail.outbox == []


class TestAdminAction:
    def test_action_requires_custom_permission(self, django_user_model):
        poll_admin = PollAdmin(Poll, AdminSite())
        user = django_user_model.objects.create_user(username='staff', password='x', is_staff=True)
        request = RequestFactory().post('/')
        request.user = user

        assert poll_admin.has_export_results_permission(request) is False

        user.user_permissions.add(Permission.objects.get(codename='export_poll_results'))
        request.user = get_user_model().objects.get(pk=user.pk)  # сброс кеша прав
        assert poll_admin.has_export_results_permission(request) is True

    def test_action_queues_celery_task(self, admin_user):
        poll = create_poll()
        poll_admin = PollAdmin(Poll, AdminSite())
        request = RequestFactory().post('/')
        request.user = admin_user

        with mock.patch('polls.admin.export_poll_results.delay') as delay, \
                mock.patch.object(PollAdmin, 'message_user'):
            poll_admin.export_results(request, Poll.objects.filter(pk=poll.pk))

        delay.assert_called_once_with([poll.pk], admin_user.pk)

    def test_action_warns_user_without_email(self, django_user_model):
        user = django_user_model.objects.create_user(username='noemail2', password='x', is_staff=True)
        poll_admin = PollAdmin(Poll, AdminSite())
        request = RequestFactory().post('/')
        request.user = user

        with mock.patch('polls.admin.export_poll_results.delay') as delay, \
                mock.patch.object(PollAdmin, 'message_user') as message_user:
            poll_admin.export_results(request, Poll.objects.none())

        delay.assert_not_called()
        message_user.assert_called_once()
