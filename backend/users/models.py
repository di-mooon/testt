from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', User.UserRoles.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class UserRoles(models.TextChoices):
        ADMIN = 'ADMIN', 'Администратор'
        USER = 'USER', 'Пользователь'

    role = models.CharField('Роль', max_length=20, choices=UserRoles.choices, default=UserRoles.USER)

    objects = UserManager()

    def __str__(self):
        return self.username or f'Пользователь «{self.pk}»'

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        permissions = [
            ('export_poll_results', 'Может выгружать результаты голосования'),
        ]
