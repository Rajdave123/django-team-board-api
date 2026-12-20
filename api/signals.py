import secrets
from django.contrib.auth.models import User
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import Company

@receiver(pre_save, sender=User)
def remember_adding_state(sender, instance, **kwargs):
    # Django clears _state.adding before emitting post_save.
    instance._company_was_adding = instance._state.adding

@receiver(post_save, sender=User)
def create_company_profile(sender, instance, created, using, raw, **kwargs):
    if raw:
        return
    if created and getattr(instance, "_company_was_adding", False):
        Company.objects.using(using).create(
            user=instance, company_name=instance.email,
            api_key=secrets.token_urlsafe(32),
        )
