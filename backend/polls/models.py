from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import BooleanField, Case, Count, ExpressionWrapper, Exists, OuterRef, Q, Value, When
from django.utils import timezone

POLL_STATUS_SCHEDULED = 'scheduled'
POLL_STATUS_ACTIVE = 'active'
POLL_STATUS_FINISHED = 'finished'
POLL_STATUS_LABELS = {
    POLL_STATUS_SCHEDULED: 'Запланировано',
    POLL_STATUS_ACTIVE: 'Активно',
    POLL_STATUS_FINISHED: 'Завершено',
}


class Character(models.Model):
    last_name = models.CharField('Фамилия', max_length=150)
    first_name = models.CharField('Имя', max_length=150)
    patronymic = models.CharField('Отчество', max_length=150, blank=True)
    photo = models.ImageField('Фотография', upload_to='characters/', blank=True)
    age = models.PositiveSmallIntegerField('Возраст')
    bio = models.TextField('Краткая биография', blank=True)

    @property
    def full_name(self):
        return ' '.join(part for part in (self.last_name, self.first_name, self.patronymic) if part)

    def __str__(self):
        return self.full_name

    class Meta:
        verbose_name = 'Персонаж'
        verbose_name_plural = 'Персонажи'
        ordering = ('last_name', 'first_name')


class PollQuerySet(models.QuerySet):
    def with_status(self, now=None):
        now = now or timezone.now()
        early_finish_reached = Exists(
            Vote.objects.filter(poll=OuterRef('pk'))
            .values('character')
            .annotate(votes_count=Count('id'))
            .filter(votes_count__gte=OuterRef('early_finish_votes')),
        )
        return self.annotate(
            early_finish_reached=Case(
                When(early_finish_votes__isnull=True, then=Value(False)),
                default=early_finish_reached,
                output_field=BooleanField(),
            ),
        ).annotate(
            is_active=ExpressionWrapper(
                Q(start_date__lt=now) & Q(end_date__gte=now) & Q(early_finish_reached=False),
                output_field=BooleanField(),
            ),
            is_finished=ExpressionWrapper(
                Q(end_date__lt=now) | (Q(start_date__lt=now) & Q(early_finish_reached=True)),
                output_field=BooleanField(),
            ),
        )


class Poll(models.Model):
    title = models.CharField('Название', max_length=255)
    start_date = models.DateTimeField('Дата и время начала')
    end_date = models.DateTimeField('Дата и время окончания')
    early_finish_votes = models.PositiveIntegerField(
        'Голосов для досрочного завершения',
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text='Если задано — голосование завершается, как только персонаж наберёт столько голосов',
    )
    characters = models.ManyToManyField(Character, related_name='polls', blank=True, verbose_name='Персонажи')
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    objects = PollQuerySet.as_manager()

    @property
    def status(self):
        if self.is_finished:
            return POLL_STATUS_FINISHED
        if self.is_active:
            return POLL_STATUS_ACTIVE
        return POLL_STATUS_SCHEDULED

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError({'end_date': 'Дата окончания должна быть позже даты начала'})

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = 'Голосование'
        verbose_name_plural = 'Голосования'
        ordering = ('-start_date', '-id')
        constraints = [
            models.CheckConstraint(condition=Q(end_date__gt=models.F('start_date')), name='poll_end_after_start'),
        ]


class Vote(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='votes', verbose_name='Голосование')
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name='votes', verbose_name='Персонаж')
    voter_fingerprint = models.CharField('Отпечаток голосующего', max_length=64)
    voter_token = models.CharField('Токен голосующего', max_length=64, blank=True, default='')
    voter_ip = models.GenericIPAddressField('IP голосующего')
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    def __str__(self):
        return f'{self.voter_ip} -> {self.character_id} ({self.poll_id})'

    class Meta:
        verbose_name = 'Голос'
        verbose_name_plural = 'Голоса'
        constraints = [
            models.UniqueConstraint(fields=('poll', 'voter_fingerprint'), name='unique_vote_per_poll_per_fingerprint'),
        ]
        indexes = [
            models.Index(fields=('poll', 'character')),
            models.Index(fields=('poll', 'voter_token')),
        ]
