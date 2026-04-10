from django.db import models


class TransactionTypeChoices(models.TextChoices):
    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"

class TransactionSourceChoices(models.TextChoices):
    MANUAL = "manual", "Manual entry"
    CSV_IMPORT = "csv_import", "CSV / bank export"
