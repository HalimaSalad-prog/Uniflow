from django.db.models import Count
import io
import qrcode
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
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
@login_required
def qr(request, ticket_id):
    t = get_object_or_404(Ticket, id=ticket_id, student=request.user)
    buf = io.BytesIO()
    qrcode.make(f"UNIFLOW|{t.code}|{t.student.username}").save(buf, format='PNG')
    return HttpResponse(buf.getvalue(), content_type='image/png')
@staff_only
def analytics(request):
    today = timezone.localdate()
    depts = list(Department.objects.annotate(total=Count('ticket')))
    labels = [d.name for d in depts]
    totals = [d.total for d in depts]

    avg_waits = []
    all_waits = []
    for d in depts:
        waits = [
            (t.called_at - t.created_at).total_seconds() / 60
            for t in d.ticket_set.exclude(called_at=None)
        ]
        all_waits += waits
        avg_waits.append(round(sum(waits) / len(waits), 1) if waits else 0)

    todays = Ticket.objects.filter(created_at__date=today)
    hour_labels = [f"{h:02d}:00" for h in range(24)]
    hourly = [todays.filter(created_at__hour=h).count() for h in range(24)]

    stats = {
        'total': Ticket.objects.count(),
        'today': todays.count(),
        'waiting': Ticket.objects.filter(status='waiting').count(),
        'serving': Ticket.objects.filter(status='serving').count(),
        'done': Ticket.objects.filter(status='done').count(),
        'served_today': Ticket.objects.filter(status='done', finished_at__date=today).count(),
        'avg_wait': round(sum(all_waits) / len(all_waits), 1) if all_waits else 0,
    }

    live = Ticket.objects.filter(status__in=ACTIVE).select_related(
        'department', 'student'
    ).order_by('department__name', '-priority', 'created_at')[:10]

    return render(request, 'analytics.html', {
        'labels': labels,
        'totals': totals,
        'avg_waits': avg_waits,
        'hour_labels': hour_labels,
        'hourly': hourly,
        'stats': stats,
        'live': live,
    })