from django.contrib import admin

from .models import Circle, Membership


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0


@admin.register(Circle)
class CircleAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "created_at")
    inlines = [MembershipInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        circle = form.instance
        Membership.objects.get_or_create(circle=circle, user=circle.owner)
