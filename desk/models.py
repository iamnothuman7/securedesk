from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils import timezone


class Item(models.Model):
    class Kind(models.TextChoices):
        TASK = "task", "Tarefa"
        INCIDENT = "incident", "Incidente"

    class Status(models.TextChoices):
        OPEN = "open", "Em aberto"
        PROGRESS = "progress", "Em andamento"
        DONE = "done", "Concluído"

    class Priority(models.TextChoices):
        LOW = "low", "Baixa"
        MEDIUM = "medium", "Média"
        HIGH = "high", "Alta"
        CRITICAL = "critical", "Crítica"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField("Título", max_length=120)
    description = models.TextField(
        "Descrição", blank=True, max_length=5000, validators=[MaxLengthValidator(5000)]
    )
    kind = models.CharField("Tipo", max_length=12, choices=Kind, default=Kind.TASK)
    status = models.CharField("Status", max_length=12, choices=Status, default=Status.OPEN)
    priority = models.CharField(
        "Prioridade", max_length=12, choices=Priority, default=Priority.MEDIUM
    )
    due_date = models.DateField("Prazo", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-pk"]
        indexes = [
            models.Index(fields=["owner", "status"]),
            models.Index(fields=["owner", "-updated_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=["task", "incident"]),
                name="item_valid_kind",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["open", "progress", "done"]),
                name="item_valid_status",
            ),
            models.CheckConstraint(
                condition=models.Q(priority__in=["low", "medium", "high", "critical"]),
                name="item_valid_priority",
            ),
        ]

    @property
    def is_overdue(self):
        return bool(
            self.due_date
            and self.due_date < timezone.localdate()
            and self.status != self.Status.DONE
        )

    def __str__(self):
        return self.title
