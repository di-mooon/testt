from rest_framework import status
from rest_framework.exceptions import APIException


class PollNotActiveError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'Голосование не активно'
    default_code = 'poll_not_active'


class AlreadyVotedError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'Вы уже голосовали в этом голосовании'
    default_code = 'already_voted'


class CharacterNotInPollError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Персонаж не участвует в этом голосовании'
    default_code = 'character_not_in_poll'


class PollNotFinishedError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'Голосование ещё не завершено, победители не определены'
    default_code = 'poll_not_finished'
