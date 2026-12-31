from datetime import date, timedelta

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.decorators import admin_required
from core.utils import paginate, redirect_back

from .forms import DutyScheduleForm
from .models import DutySchedule


def _parse_date(text, fallback):
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        return fallback


@admin_required
def duty_list(request):
    """
    Two ways to look at the schedule:
      ?view=week  (default) - a Monday-to-Sunday calendar
      ?view=list            - a searchable table
    """
    view = 'list' if request.GET.get('view') == 'list' else 'week'
    today = timezone.localdate()

    if view == 'week':
        chosen = _parse_date(request.GET.get('start'), today)
        week_start = chosen - timedelta(days=chosen.weekday())          # go back to Monday
        days = [week_start + timedelta(days=i) for i in range(7)]
        duties = DutySchedule.objects.filter(date__range=(days[0], days[-1]))
        by_day = {d: [] for d in days}
        for duty in duties:
            by_day[duty.date].append(duty)
        context = {
            'view': view, 'today': today,
            'week_days': [{'date': d, 'duties': by_day[d], 'is_today': d == today} for d in days],
            'week_start': days[0], 'week_end': days[-1],
            'prev_week': days[0] - timedelta(days=7),
            'next_week': days[0] + timedelta(days=7),
            'this_week': today - timedelta(days=today.weekday()),
        }
        return render(request, 'duties/list.html', context)

    duties = DutySchedule.objects.all()
    q = request.GET.get('q', '').strip()
    for word in q.split():
        duties = duties.filter(Q(staff_name__icontains=word) | Q(location__icontains=word))
    duty_type = request.GET.get('type', '')
    if duty_type:
        duties = duties.filter(duty_type=duty_type)
    when = request.GET.get('when', 'upcoming')
    if when == 'past':
        duties = duties.filter(date__lt=today).order_by('-date', '-start_time')
    elif when != 'all':
        when = 'upcoming'
        duties = duties.filter(date__gte=today)

    context = {
        'view': view, 'today': today, 'q': q, 'type': duty_type, 'when': when,
        'type_choices': DutySchedule.DutyType.choices,
        **paginate(request, duties),
    }
    return render(request, 'duties/list.html', context)


@admin_required
def duty_add(request):
    initial = {}
    if request.GET.get('date'):                     # the "+" button on a calendar day
        initial['date'] = _parse_date(request.GET['date'], timezone.localdate())
    form = DutyScheduleForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        duty = form.save()
        messages.success(request, f'Duty scheduled for {duty.staff_name}.')
        return redirect('duties:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Schedule Duty', 'back_url': 'duties:list', 'nav': 'duties'})


@admin_required
def duty_edit(request, pk):
    duty = get_object_or_404(DutySchedule, pk=pk)
    form = DutyScheduleForm(request.POST or None, instance=duty)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Duty updated.')
        return redirect('duties:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Edit Duty', 'back_url': 'duties:list', 'nav': 'duties'})


@admin_required
@require_POST
def duty_delete(request, pk):
    get_object_or_404(DutySchedule, pk=pk).delete()
    messages.success(request, 'Duty deleted.')
    return redirect_back(request, 'duties:list')
