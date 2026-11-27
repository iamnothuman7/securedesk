from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from desk.models import Item


class Command(BaseCommand):
    help = "Add fictional examples to an existing account; never creates credentials."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)

    def handle(self, *args, **options):
        try:
            user = get_user_model().objects.get(username=options["username"])
        except get_user_model().DoesNotExist as exc:
            raise CommandError("Crie a conta pela interface antes de adicionar exemplos.") from exc
        today = timezone.localdate()
        examples = [
            ("Revisar permissões da conta", "task", "open", "high", 2),
            ("Investigar falha no ambiente de testes", "incident", "progress", "critical", 0),
            ("Documentar a rotina de backup", "task", "open", "medium", 5),
            ("Atualizar dependências do laboratório", "task", "progress", "high", 1),
            ("Registrar solução do erro de acesso", "incident", "done", "medium", -1),
            ("Organizar o plano da próxima semana", "task", "open", "low", 7),
        ]
        created = 0
        for title, kind, status, priority, days in examples:
            _, added = Item.objects.get_or_create(
                owner=user,
                title=title,
                defaults={
                    "description": (
                        "Exemplo fictício para explorar o SecureDesk.\n\n"
                        "Registre o contexto, revise os próximos passos e atualize "
                        "o status quando terminar."
                    ),
                    "kind": kind,
                    "status": status,
                    "priority": priority,
                    "due_date": today + timedelta(days=days),
                },
            )
            created += added
        self.stdout.write(self.style.SUCCESS(f"{created} exemplos adicionados."))
