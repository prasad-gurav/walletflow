from decimal import Decimal

from core.models import User
from django.core.validators import MinValueValidator
from django.db import models

from .choices import TransactionSourceChoices, TransactionTypeChoices


class Category(models.Model):
    """User-defined bucket for transactions (Food, Rent, Salary, …)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=100)
    color = models.CharField(
        max_length=7,
        blank=True,
        default="",
        help_text="Optional hex color for charts (e.g. #3B82F6).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="transactions_category_user_name_uniq",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Tag(models.Model):
    """Optional labels for flexible grouping (e.g. trip-2026, tax-deductible)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="transaction_tags",
    )
    name = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="transactions_tag_user_name_uniq",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Transaction(models.Model):
    """
    A single money movement for a user.

    Amount is always non-negative; ``type`` distinguishes income vs expense.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )
    type = models.CharField(
        max_length=16,
        choices=TransactionTypeChoices.choices,
        db_index=True,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="transactions",
    )
    description = models.CharField(max_length=512, blank=True)
    occurred_at = models.DateTimeField()
    currency = models.CharField(max_length=3, default="USD")
    tags = models.ManyToManyField(Tag, blank=True, related_name="transactions")
    source = models.CharField(
        max_length=32,
        choices=TransactionSourceChoices.choices,
        default=TransactionSourceChoices.MANUAL,
    )
    # Set on imports to deduplicate re-uploads (bank id, CSV row hash, etc.)
    external_id = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-occurred_at", "-pk"]
        indexes = [
            models.Index(fields=["user", "-occurred_at"]),
            models.Index(fields=["user", "type", "-occurred_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "external_id"],
                condition=models.Q(external_id__isnull=False),
                name="transactions_txn_user_external_id_uniq",
            ),
        ]

    def __str__(self) -> str:
        sign = "+" if self.type == self.Type.INCOME else "-"
        return f"{sign}{self.amount} {self.currency} @ {self.occurred_at.date()}"
