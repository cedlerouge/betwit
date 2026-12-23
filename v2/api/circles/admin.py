from django.contrib import admin

from .models import Circle, Membership


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0


@admin.register(Circle)
class CircleAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "created_at")
    inlines = [MembershipInline]
