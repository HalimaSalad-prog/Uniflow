from django.contrib import admin
from .models import Department, Ticket

admin.site.register(Department)
admin.site.register(Ticket)
admin.site.site_header = "UniFlow Administration"