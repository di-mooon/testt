import logging

from django.contrib.auth import get_user_model
from django.core.mail import EmailMessage
from django.utils import timezone

from polls.exports import build_results_workbook, workbook_to_bytes
from polls.models import Poll
from voting.celery import app

logger = logging.getLogger(__name__)

XLSX_CONTENT_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


@app.task(ignore_result=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def export_poll_results(poll_ids, user_id):
    user = get_user_model().objects.filter(pk=user_id).first()
    if not user or not user.email:
        logger.warning('Экспорт результатов: у пользователя id=%s нет email, письмо не отправлено', user_id)
        return

    polls = list(Poll.objects.with_status().filter(pk__in=poll_ids))
    if not polls:
        logger.warning('Экспорт результатов: голосования %s не найдены', poll_ids)
        return

    content = workbook_to_bytes(build_results_workbook(polls))
    filename = f'poll_results_{timezone.now():%Y%m%d_%H%M}.xlsx'

    email = EmailMessage(
        subject='Результаты голосований',
        body='Выгрузка результатов голосований во вложении: {titles}'.format(
            titles=', '.join(f'«{poll.title}»' for poll in polls),
        ),
        to=[user.email],
    )
    email.attach(filename, content, XLSX_CONTENT_TYPE)
    email.send()
    logger.info('Экспорт результатов %s отправлен на %s', poll_ids, user.email)
