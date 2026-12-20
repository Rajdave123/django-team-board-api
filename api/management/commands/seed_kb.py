from django.core.management.base import BaseCommand
from api.models import KBEntry

ENTRIES = [
    ("What is select_related in Django ORM?", "select_related uses a SQL JOIN to fetch related single-valued objects in one query.", "database"),
    ("When should I use prefetch_related?", "prefetch_related runs separate database queries and combines related objects in Python.", "database"),
    ("How does transaction.atomic() work?", "transaction.atomic() commits a block of database changes together or rolls them back on error.", "database"),
    ("What are Q objects in Django?", "Q objects combine database conditions using AND, OR and NOT.", "framework"),
    ("What is a JWT token?", "A JWT token carries signed claims that an API can validate for authentication.", "api"),
    ("How does JWT authentication work?", "A client sends a signed JWT access token in the Authorization Bearer header.", "api"),
    ("What is REST pagination?", "REST pagination splits API results into pages to limit response size.", "api"),
    ("What is an API rate limit?", "An API rate limit restricts requests over a time interval to protect service capacity.", "api"),
    ("What is a Django signal?", "A Django signal notifies receivers when an event such as post_save occurs.", "framework"),
    ("What is Django middleware?", "Django middleware processes requests and responses around a view.", "framework"),
    ("What is a cloud availability zone?", "An availability zone is an isolated location within a cloud region.", "cloud"),
    ("How does cloud autoscaling work?", "Cloud autoscaling adjusts capacity in response to demand or configured metrics.", "cloud"),
    ("What is a database index?", "A database index speeds up some searches at the cost of storage and write overhead.", "database"),
    ("What is idempotency in an API?", "An idempotent operation has the same intended effect when repeated.", "general"),
]

class Command(BaseCommand):
    help = "Seed the knowledge base with example entries. Safe to run repeatedly."

    def handle(self, *args, **options):
        created = 0
        for question, answer, category in ENTRIES:
            _, is_new = KBEntry.objects.get_or_create(
                question=question, defaults={"answer": answer, "category": category}
            )
            created += int(is_new)
        self.stdout.write(self.style.SUCCESS(f"Created {created} KB entries."))
