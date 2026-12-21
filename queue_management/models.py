from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=5, unique=True)
    avg_minutes = models.PositiveIntegerField(default=5)

    def __str__(self):
        return self.name