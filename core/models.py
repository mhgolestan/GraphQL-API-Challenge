import secrets
import string
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Plan(models.TextChoices):
    HOBBY = 'Hobby', 'Hobby'
    PRO = 'Pro', 'Pro'


def generate_user_id():
    """Generate a user ID in the format u_[a-Z0-9]+"""
    random_part = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(20))
    return f"u_{random_part}"


def generate_app_id():
    """Generate an app ID in the format app_[a-Z0-9]+"""
    random_part = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(20))
    return f"app_{random_part}"


class User(AbstractUser):
    plan = models.CharField(
        max_length=10,
        choices=Plan.choices,
        default=Plan.HOBBY
    )
    user_id = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="User ID in format u_[a-Z0-9]+"
    )
    created_at = models.DateTimeField(default=timezone.now)
    
    async def asave(self, *args, **kwargs):
        if not self.user_id:
            while True:
                user_id = generate_user_id()
                if not await User.objects.filter(user_id=user_id).aexists():
                    self.user_id = user_id
                    break
        if not self.username:
            self.username = self.user_id
        await super().asave(*args, **kwargs)
    
    def save(self, *args, **kwargs):
        if not self.user_id:
            while True:
                user_id = generate_user_id()
                if not User.objects.filter(user_id=user_id).exists():
                    self.user_id = user_id
                    break
        if not self.username:
            self.username = self.user_id
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'users'


class DeployedApp(models.Model):
    app_id = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="App ID in format app_[a-Z0-9]+"
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='apps'
    )
    active = models.BooleanField(default=True)
    app_name = models.CharField(max_length=255, blank=True)
    deployed_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)
    
    async def asave(self, *args, **kwargs):
        if not self.app_id:
            while True:
                app_id = generate_app_id()
                if not await DeployedApp.objects.filter(app_id=app_id).aexists():
                    self.app_id = app_id
                    break
        if self.pk is not None:  # Updating existing object
            self.updated_at = timezone.now()
        await super().asave(*args, **kwargs)
    
    def save(self, *args, **kwargs):
        if not self.app_id:
            while True:
                app_id = generate_app_id()
                if not DeployedApp.objects.filter(app_id=app_id).exists():
                    self.app_id = app_id
                    break
        if self.pk is not None:  # Updating existing object
            self.updated_at = timezone.now()
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'deployed_apps'

