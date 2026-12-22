from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Department, Ticket

ACTIVE = ['waiting', 'serving']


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
    # a student can only hold one active ticket at a time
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