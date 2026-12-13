"""Secure first-run administrator creation. No password is stored in source code.

Interactive:        python manage.py create_admin
Non-interactive:    set DJANGO_ADMIN_USERNAME, DJANGO_ADMIN_EMAIL, DJANGO_ADMIN_PASSWORD, then run the command.
"""
import getpass
import os

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the default administrator (staff + superuser) without hardcoding a password."

    def handle(self, *args, **opts):
        User = get_user_model()
        username = os.environ.get("DJANGO_ADMIN_USERNAME") or input("Admin username: ").strip()
        email = os.environ.get("DJANGO_ADMIN_EMAIL") or input("Admin email: ").strip()
        password = os.environ.get("DJANGO_ADMIN_PASSWORD")
        if not password:
            password = getpass.getpass("Admin password: ")
            if password != getpass.getpass("Confirm password: "):
                raise CommandError("Passwords did not match.")
        if not username:
            raise CommandError("A username is required.")
        if User.objects.filter(username__iexact=username).exists():
            raise CommandError(f"User '{username}' already exists.")
        try:
            password_validation.validate_password(password, User(username=username, email=email))
        except ValidationError as exc:
            raise CommandError("Weak password: " + " ".join(exc.messages))
        User.objects.create_superuser(username=username, email=email, password=password, first_name="Administrator")
        self.stdout.write(self.style.SUCCESS(f"Administrator '{username}' created. Sign in at /manage/login/"))
