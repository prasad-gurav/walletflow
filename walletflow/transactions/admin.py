from django.contrib import admin

from .models import Category, Tag, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "color", "updated_at")
    list_filter = ("user",)
    search_fields = ("name",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "created_at")
    list_filter = ("user",)
    search_fields = ("name",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "occurred_at",
        "user",
        "type",
        "amount",
        "currency",
        "category",
        "source",
    )
    list_filter = ("type", "source", "currency", "user")
    search_fields = ("description", "external_id")
    autocomplete_fields = ("user", "category")
    filter_horizontal = ("tags",)
    date_hierarchy = "occurred_at"
