from django.contrib import admin, messages
from django.db.models import Count
from django.utils.html import format_html

from polls.models import POLL_STATUS_LABELS, Character, Poll, Vote
from polls.tasks import export_poll_results


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'age', 'photo_preview')
    search_fields = ('last_name', 'first_name', 'patronymic')

    @admin.display(description='ФИО')
    def full_name(self, character):
        return character.full_name

    @admin.display(description='Фото')
    def photo_preview(self, character):
        if not character.photo:
            return '—'
        return format_html('<img src="{}" style="max-height: 48px;" alt="фото">', character.photo.url)


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'start_date', 'end_date', 'early_finish_votes', 'status_display', 'votes_total')
    list_filter = ('start_date', 'end_date')
    search_fields = ('title',)
    filter_horizontal = ('characters',)
    actions = ('export_results',)

    def get_queryset(self, request):
        return super().get_queryset(request).with_status().annotate(votes_total_annotated=Count('votes'))

    @admin.display(description='Статус')
    def status_display(self, poll):
        return POLL_STATUS_LABELS.get(poll.status, poll.status)

    @admin.display(description='Голосов', ordering='votes_total_annotated')
    def votes_total(self, poll):
        return poll.votes_total_annotated

    @admin.action(description='Выгрузить результаты в XLSX (на email)', permissions=('export_results',))
    def export_results(self, request, queryset):
        if not request.user.email:
            self.message_user(
                request, 'У вашего пользователя не указан email — выгрузку отправить некуда', messages.ERROR,
            )
            return
        export_poll_results.delay(list(queryset.values_list('id', flat=True)), request.user.id)
        self.message_user(request, f'Выгрузка запущена, письмо придёт на {request.user.email}', messages.SUCCESS)

    def has_export_results_permission(self, request):
        return request.user.has_perm('users.export_poll_results')


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'poll', 'character', 'voter_ip', 'created_at')
    list_filter = ('poll',)
    list_select_related = ('poll', 'character')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
