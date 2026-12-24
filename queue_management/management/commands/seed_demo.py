import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from queue_management.models import Department, Ticket


class Command(BaseCommand):
    help = 'Create sample tickets so the dashboard looks full for a demonstration'

    def handle(self, *args, **options):
        depts = list(Department.objects.all())
        if not depts:
            self.stdout.write('Add departments first.')
            return

        students = []
        for i in range(1, 9):
            user, created = User.objects.get_or_create(username=f'demo_student{i}')
            if created:
                user.set_unusable_password()
                user.save()
            students.append(user)

        now = timezone.localtime()
        counters = {}
        made = 0
        for days_back in range(7, -1, -1):
            day = now - timedelta(days=days_back)
            for _ in range(random.randint(15, 35)):
                dept = random.choice(depts)
                hour = random.choice([8, 9, 9, 10, 10, 11, 12, 12, 13, 13, 14, 15, 16, 17])
                created_at = day.replace(hour=hour, minute=random.randint(0, 59), second=0, microsecond=0)
                called_at = created_at + timedelta(minutes=random.randint(2, 20))
                finished_at = called_at + timedelta(minutes=dept.avg_minutes)
                if finished_at > now:
                    continue
                key = (dept.id, created_at.date())
                counters[key] = counters.get(key, 0) + 1
                ticket = Ticket.objects.create(
                    student=random.choice(students),
                    department=dept,
                    number=counters[key],
                    status=random.choices(['done', 'skipped'], weights=[9, 1])[0],
                    priority=1 if random.random() < 0.1 else 0,
                    called_at=called_at,
                    finished_at=finished_at,
                )
                Ticket.objects.filter(pk=ticket.pk).update(created_at=created_at)
                made += 1
        self.stdout.write(f'Created {made} sample tickets.')
