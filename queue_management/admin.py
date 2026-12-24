from django.contrib import admin
from .models import Department, Ticket


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'avg_minutes']
    search_fields = ['name', 'code']


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['code', 'student', 'department', 'status', 'priority', 'created_at']
    list_filter = ['status', 'department', 'priority']
    search_fields = ['student__username']


admin.site.index_title = 'Manage UniFlow'
