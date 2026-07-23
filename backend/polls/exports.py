import io
import re

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font

from polls import services
from polls.models import POLL_STATUS_LABELS

SHEET_TITLE_FORBIDDEN = re.compile(r'[\\/*?:\[\]]')
SHEET_TITLE_MAX_LEN = 31
DATE_FORMAT = '%Y-%m-%d %H:%M'


def build_results_workbook(polls):
    workbook = Workbook()
    workbook.remove(workbook.active)
    for poll in polls:
        _fill_poll_sheet(workbook, poll)
    return workbook


def workbook_to_bytes(workbook):
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _sheet_title(poll):
    title = SHEET_TITLE_FORBIDDEN.sub(' ', f'{poll.pk} {poll.title}')
    return title[:SHEET_TITLE_MAX_LEN]


def _fill_poll_sheet(workbook, poll):
    sheet = workbook.create_sheet(title=_sheet_title(poll))
    bold = Font(bold=True)

    sheet.append([poll.title])
    sheet['A1'].font = bold
    sheet.append(['Начало', timezone.localtime(poll.start_date).strftime(DATE_FORMAT)])
    sheet.append(['Окончание', timezone.localtime(poll.end_date).strftime(DATE_FORMAT)])
    sheet.append(['Статус', POLL_STATUS_LABELS.get(poll.status, poll.status)])
    sheet.append([])

    header_row = sheet.max_row + 1
    sheet.append(['Персонаж', 'Голосов', 'Победитель'])
    for cell in sheet[header_row]:
        cell.font = bold

    winner_ids = {character.pk for character in services.get_winners(poll)} if poll.is_finished else set()
    for character in services.get_characters_with_votes(poll):
        sheet.append([character.full_name, character.votes_count, 'Да' if character.pk in winner_ids else ''])

    sheet.column_dimensions['A'].width = 40
    sheet.column_dimensions['B'].width = 12
    sheet.column_dimensions['C'].width = 12
