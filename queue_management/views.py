import io
from datetime import timedelta

import qrcode
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Department, Ticket

ACTIVE = ['waiting', 'serving']
staff_only = user_passes_test(lambda u: u.is_staff)


def register(request):
    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('home')
    return render(request, 'register.html', {'form': form})


@login_required
def home(request):
    active = Ticket.objects.filter(student=request.user, status__in=ACTIVE).first()
    history = Ticket.objects.filter(student=request.user).exclude(status__in=ACTIVE)[:10]
    return render(request, 'home.html', {
        'departments': Department.objects.all(),
        'active': active,
        'history': history,
    })


@login_required
@require_POST
def join(request, dept_id):
    if Ticket.objects.filter(student=request.user, status__in=ACTIVE).exists():
        return redirect('home')
    dept = get_object_or_404(Department, id=dept_id)
    today_count = Ticket.objects.filter(
        department=dept, created_at__date=timezone.localdate()
    ).count()
    Ticket.objects.create(
        student=request.user,
        department=dept,
        number=today_count + 1,
        reason=request.POST.get('reason', ''),
        priority=1 if request.POST.get('urgent') else 0,
    )
    return redirect('home')


@login_required
def qr(request, ticket_id):
    t = get_object_or_404(Ticket, id=ticket_id, student=request.user)
    buf = io.BytesIO()
    qrcode.make(f"UNIFLOW|{t.code}|{t.student.username}").save(buf, format='PNG')
    return HttpResponse(buf.getvalue(), content_type='image/png')


@staff_only
def staff(request):
    today = timezone.localdate()
    data = []
    for d in Department.objects.all():
        data.append({
            'dept': d,
            'serving': d.ticket_set.filter(status='serving'),
            'waiting': d.ticket_set.filter(status='waiting').order_by('-priority', 'created_at'),
            'done_today': d.ticket_set.filter(status='done', finished_at__date=today).count(),
        })
    return render(request, 'staff.html', {'data': data})


@staff_only
@require_POST
def call_next(request, dept_id):
    t = Ticket.objects.filter(
        department_id=dept_id, status='waiting'
    ).order_by('-priority', 'created_at').first()
    if t:
        t.status = 'serving'
        t.called_at = timezone.now()
        t.save()
    return redirect('staff')


@staff_only
@require_POST
def finish(request, ticket_id, action):
    t = get_object_or_404(Ticket, id=ticket_id)
    if action in ('done', 'skipped'):
        t.status = action
        t.finished_at = timezone.now()
        t.save()
    return redirect('staff')


@staff_only
def analytics(request):
    now = timezone.localtime()
    today = now.date()
    yesterday = today - timedelta(days=1)
    palette = ['#2563eb', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899', '#64748b']

    depts = list(Department.objects.annotate(total=Count('ticket')))
    labels = [d.name for d in depts]
    totals = [d.total for d in depts]
    grand = sum(totals)
    legend = [{
        'name': d.name,
        'total': d.total,
        'pct': round(d.total * 100 / grand) if grand else 0,
        'color': palette[i % len(palette)],
    } for i, d in enumerate(depts)]

    avg_waits, all_waits = [], []
    for d in depts:
        waits = [
            (t.called_at - t.created_at).total_seconds() / 60
            for t in d.ticket_set.exclude(called_at=None) if t.called_at >= t.created_at
        ]
        all_waits += waits
        avg_waits.append(round(sum(waits) / len(waits), 1) if waits else 0)

    todays = Ticket.objects.filter(created_at__date=today)
    h_total, h_served, h_skipped = [0] * 24, [0] * 24, [0] * 24
    for t in todays:
        h = timezone.localtime(t.created_at).hour
        h_total[h] += 1
        if t.status == 'done':
            h_served[h] += 1
        elif t.status == 'skipped':
            h_skipped[h] += 1
    hour_labels = [f"{h:02d}:00" for h in range(24)]

    def change(now_v, before_v):
        if not before_v:
            return None
        return round((now_v - before_v) * 100 / before_v, 1)

    today_count = todays.count()
    yesterday_count = Ticket.objects.filter(created_at__date=yesterday).count()
    served_today = Ticket.objects.filter(status='done', finished_at__date=today).count()
    served_yesterday = Ticket.objects.filter(status='done', finished_at__date=yesterday).count()

    stats = {
        'today': today_count,
        'served_today': served_today,
        'done': Ticket.objects.filter(status='done').count(),
        'waiting': Ticket.objects.filter(status='waiting').count(),
        'serving': Ticket.objects.filter(status='serving').count(),
        'avg_wait': round(sum(all_waits) / len(all_waits), 1) if all_waits else 0,
        'active_depts': sum(1 for d in depts if d.ticket_set.filter(status__in=ACTIVE).exists()),
        'dept_count': len(depts),
        'urgent_today': todays.filter(priority=1).count(),
        'skipped_today': todays.filter(status='skipped').count(),
        'students': User.objects.filter(is_staff=False).count(),
    }

    day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    blocks = [(8, 10), (10, 12), (12, 14), (14, 16), (16, 18)]
    grid = [[0] * 7 for _ in blocks]
    for t in Ticket.objects.filter(created_at__gte=now - timedelta(days=30)):
        lt = timezone.localtime(t.created_at)
        for bi, (a, b) in enumerate(blocks):
            if a <= lt.hour < b:
                grid[bi][lt.weekday()] += 1
    peak = max([max(r) for r in grid] + [1])
    heat = []
    for bi, (a, b) in enumerate(blocks):
        cells = []
        for v in grid[bi]:
            alpha = round(0.12 + 0.88 * v / peak, 2) if v else 0.05
            cells.append({'v': v, 'alpha': alpha})
        heat.append({'label': f"{a:02d}:00-{b:02d}:00", 'cells': cells})

    live = Ticket.objects.filter(status__in=ACTIVE).select_related(
        'department', 'student'
    ).order_by('department__name', '-priority', 'created_at')[:8]

    return render(request, 'analytics.html', {
        'now': now,
        'stats': stats,
        'trend_today': change(today_count, yesterday_count),
        'trend_served': change(served_today, served_yesterday),
        'labels': labels,
        'totals': totals,
        'grand': grand,
        'legend': legend,
        'avg_waits': avg_waits,
        'palette': palette,
        'hour_labels': hour_labels,
        'h_total': h_total,
        'h_served': h_served,
        'h_skipped': h_skipped,
        'day_names': day_names,
        'heat': heat,
        'live': live,
    })


