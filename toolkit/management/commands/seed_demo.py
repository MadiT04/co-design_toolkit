"""Fill the database with demo content.

Run:  python manage.py seed_demo
Safe to run more than once: existing rows are kept, missing ones are added.
Edit CONFIG below to change what gets created.
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from toolkit.models import Domain, FeedbackQuestion, Resident, Technology

CONFIG = {
    "caregiver": {"username": "caregiver", "password": "demo-pass-123"},
    "residents": ["Emma", "Daan", "Sophie"],
    # key, name, icon, description
    "domains": [
        ("financial", "Financial", "💰", "Technology to help you with money."),
        ("daily-structure", "Daily structure", "📅", "Technology to help you plan your day."),
        ("social-contacts", "Social contacts", "👥", "Technology to help you stay in touch with others."),
        ("health", "Health", "💚", "Technology to help you look after your body."),
        ("emotions", "Emotions", "🙂", "Technology to help you with how you feel."),
        ("living-environment", "Living environment", "🏠", "Technology to help you around the house."),
    ],
    # domain key, name, rating, description, link
    "technologies": [
        ("social-contacts", "WhatsApp", "4.5", "Easy and popular app to message friends and family.", "https://www.whatsapp.com"),
        ("daily-structure", "Google Calendar", "4.0", "A calendar that reminds you of appointments.", "https://calendar.google.com"),
    ],
    # audience, kind, text  (general questions, asked for every technology)
    "general_questions": [
        ("resident", "smiley", "How did the technology work for you?"),
        ("resident", "text", "What did you like or dislike?"),
        ("caregiver", "yes_no", "Did the resident use the technology since last session?"),
        ("caregiver", "smiley", "How much help did the resident need?"),
        ("caregiver", "text", "Anything else you noticed?"),
    ],
}


class Command(BaseCommand):
    help = "Create demo caregiver, residents, domains, technologies and feedback questions."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        cg = CONFIG["caregiver"]
        user, created = User.objects.get_or_create(username=cg["username"])
        if created:
            user.set_password(cg["password"])
            user.save()
            self.stdout.write(f"Caregiver login: {cg['username']} / {cg['password']}")

        for name in CONFIG["residents"]:
            Resident.objects.get_or_create(display_name=name)

        domains = {}
        for order, (key, name, icon, desc) in enumerate(CONFIG["domains"]):
            domains[key], _ = Domain.objects.get_or_create(
                key=key, defaults={"name": name, "icon": icon, "description": desc, "order": order}
            )

        for key, name, rating, desc, link in CONFIG["technologies"]:
            Technology.objects.get_or_create(
                name=name,
                domain=domains[key],
                defaults={"rating": rating, "description": desc, "link": link},
            )

        for order, (audience, kind, text) in enumerate(CONFIG["general_questions"]):
            FeedbackQuestion.objects.get_or_create(
                text=text,
                technology=None,
                defaults={"audience": audience, "kind": kind, "order": order},
            )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))