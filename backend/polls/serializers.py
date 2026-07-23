from rest_framework import serializers

from polls import services
from polls.models import Character, Poll


class CharacterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Character
        fields = ('id', 'last_name', 'first_name', 'patronymic', 'photo', 'age', 'bio')


class CharacterWithVotesSerializer(CharacterSerializer):
    votes_count = serializers.IntegerField(read_only=True)

    class Meta(CharacterSerializer.Meta):
        fields = CharacterSerializer.Meta.fields + ('votes_count',)


class PollListSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)

    class Meta:
        model = Poll
        fields = ('id', 'title', 'start_date', 'end_date', 'early_finish_votes', 'status')


class PollDetailSerializer(PollListSerializer):
    characters = serializers.SerializerMethodField()
    total_votes = serializers.IntegerField(read_only=True)

    class Meta(PollListSerializer.Meta):
        fields = PollListSerializer.Meta.fields + ('total_votes', 'characters')

    def get_characters(self, poll):
        characters = services.get_characters_with_votes(poll)
        return CharacterWithVotesSerializer(characters, many=True, context=self.context).data


class VoteCreateSerializer(serializers.Serializer):
    character = serializers.IntegerField(min_value=1, help_text='ID персонажа')
