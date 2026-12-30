"""Platform-side company bootstrap. There is no anonymous tenant registration."""

from getpass import getpass
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from erp.models import Company, Role, Account
from erp.security import log


class Command(BaseCommand):
    help = "Provision an isolated company and its first administrator"

    def add_arguments(self, parser):
        for arg in ("code", "name", "handle", "email"):
            parser.add_argument(arg)

    @transaction.atomic
    def handle(self, code, name, handle, email, **kwargs):
        code = code.strip().upper()
        if not code or Company.objects.filter(code__iexact=code).exists():
            raise CommandError("Invalid or existing company code")
        company = Company.objects.create(name=name, code=code)
        role = Role.objects.create(
            company=company, administrator=True, name="Company Admin"
        )
        admin = Account(company=company, role=role, handle=handle.lower(), email=email)
        password = getpass("Administrator password: ")
        if password != getpass("Repeat password: "):
            raise CommandError("Passwords differ")
        try:
            validate_password(password, admin)
            admin.set_password(password)
            admin.full_clean()
        except ValidationError as exc:
            raise CommandError(str(exc))
        admin.save()
        log(None, admin, "provisioned")
        self.stdout.write("Company created")
