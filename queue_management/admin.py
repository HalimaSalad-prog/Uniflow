from django.contrib import admin
from django.db.models import Count, Q
from .models import Department, Ticket


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'avg_minutes', 'waiting', 'total']
    search_fields = ['name', 'code']
    ordering = ['name']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            total_count=Count('ticket'),
            waiting_count=Count('ticket', filter=Q(ticket__status='waiting')),
        )

    @admin.display(description='Waiting now', ordering='waiting_count')
    def waiting(self, obj):
        return obj.waiting_count

    @admin.display(description='Total tickets', ordering='total_count')
    def total(self, obj):
        return obj.total_count


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['code', 'student', 'department', 'status', 'priority', 'created_at']
    list_filter = ['status', 'department', 'priority']
    search_fields = ['student__username']


admin.site.index_title = 'Manage UniFlow'
