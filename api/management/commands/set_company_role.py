from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from api.models import Company

class Command(BaseCommand):
    help = "Set a company's platform role from a trusted operator shell."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("role", choices=Company.Role.values)

    def handle(self, *args, **options):
        try:
            company = User.objects.get(username=options["username"]).company
        except (User.DoesNotExist, Company.DoesNotExist) as exc:
            raise CommandError("Company user not found.") from exc
        company.role = options["role"]
        company.save(update_fields=["role"])
        self.stdout.write(self.style.SUCCESS(f"Role updated to {company.role}."))
