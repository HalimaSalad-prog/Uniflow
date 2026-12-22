from django.db import models
from django.db.models import Q
from django.contrib.auth.models import User


class Department(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=5, unique=True)
    avg_minutes = models.PositiveIntegerField(default=5)

    def __str__(self):
        return self.name


class Ticket(models.Model):
    STATUS = [
        ('waiting', 'Waiting'),
        ('serving', 'Serving'),
        ('done', 'Completed'),
        ('skipped', 'Skipped'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    number = models.PositiveIntegerField()
    reason = models.CharField(max_length=200, blank=True)
    priority = models.IntegerField(default=0)  # 1 = urgent
    status = models.CharField(max_length=10, choices=STATUS, default='waiting')
    created_at = models.DateTimeField(auto_now_add=True)
    called_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def code(self):
        return f"{self.department.code}-{self.number:03d}"

    def position(self):
        if self.status != 'waiting':
            return 0
        ahead = Ticket.objects.filter(
            department=self.department, status='waiting'
        ).filter(
            Q(priority__gt=self.priority) |
            Q(priority=self.priority, created_at__lt=self.created_at)
        ).count()
        return ahead + 1

    def wait_minutes(self):
        return max(self.position() - 1, 0) * self.department.avg_minutes

    def __str__(self):
        return self.code