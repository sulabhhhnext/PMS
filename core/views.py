from django.db.models import Count, Q
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from complaints.models import Complaint
from duties.models import DutySchedule
from medical.models import MedicalRequest
from prisoners.models import Prisoner
from visits.models import VisitRequest

from .decorators import admin_required


@admin_required
def dashboard(request):
    today = timezone.localdate()

    # One query gives us all the prisoner numbers.
    counts = Prisoner.objects.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(status=Prisoner.Status.ACTIVE)),
        released=Count('id', filter=Q(status=Prisoner.Status.RELEASED)),
    )
    pending_visits = VisitRequest.objects.filter(status=VisitRequest.Status.PENDING).count()
    pending_medical = MedicalRequest.objects.filter(status=MedicalRequest.Status.PENDING).count()
    upcoming_duties = DutySchedule.objects.filter(date__gte=today).count()

    stats = [
        {'label': 'Total Prisoners', 'value': counts['total'], 'icon': 'bi-people', 'tone': 'blue',
         'url': reverse('prisoners:list')},
        {'label': 'Active Prisoners', 'value': counts['active'], 'icon': 'bi-person-check', 'tone': 'green',
         'url': reverse('prisoners:list') + '?status=ACTIVE'},
        {'label': 'Released Prisoners', 'value': counts['released'], 'icon': 'bi-box-arrow-up-right', 'tone': 'slate',
         'url': reverse('prisoners:list') + '?status=RELEASED'},
        {'label': 'Pending Visit Requests', 'value': pending_visits, 'icon': 'bi-person-lines-fill', 'tone': 'amber',
         'url': reverse('visits:list') + '?status=PENDING'},
        {'label': 'Pending Medical Requests', 'value': pending_medical, 'icon': 'bi-bag-plus', 'tone': 'red',
         'url': reverse('medical:list') + '?status=PENDING'},
        {'label': 'Upcoming Duty Schedules', 'value': upcoming_duties, 'icon': 'bi-clock-history', 'tone': 'violet',
         'url': reverse('duties:list') + '?view=list'},
    ]

    # Recent activity: the newest records from every module, mixed together.
    events = []
    for p in Prisoner.objects.order_by('-created_at')[:5]:
        events.append({'when': p.created_at, 'icon': 'bi-person-plus', 'tone': 'blue', 'url': p.get_absolute_url(),
                       'text': f'{p.full_name} ({p.prisoner_id}) was added to the register'})
    for v in VisitRequest.objects.select_related('prisoner').order_by('-created_at')[:5]:
        events.append({'when': v.created_at, 'icon': 'bi-people', 'tone': 'amber', 'url': reverse('visits:list'),
                       'text': f'{v.visitor_name} requested a visit to {v.prisoner.full_name} ({v.get_status_display()})'})
    for m in MedicalRequest.objects.select_related('prisoner').order_by('-created_at')[:5]:
        events.append({'when': m.created_at, 'icon': 'bi-bag-plus', 'tone': 'red', 'url': reverse('medical:list'),
                       'text': f'Medical request for {m.prisoner.full_name}: {m.medical_issue}'})
    for c in Complaint.objects.select_related('prisoner').order_by('-created_at')[:5]:
        events.append({'when': c.created_at, 'icon': 'bi-chat-left-text', 'tone': 'violet', 'url': c.get_absolute_url(),
                       'text': f'Complaint {c.complaint_id} from {c.prisoner.full_name} ({c.get_status_display()})'})
    events.sort(key=lambda e: e['when'], reverse=True)

    status_rows = {r['status']: r['n'] for r in Prisoner.objects.order_by().values('status').annotate(n=Count('id'))}
    status_breakdown = [
        {'label': label, 'value': status_rows.get(value, 0), 'code': value,
         'percent': round(status_rows.get(value, 0) * 100 / counts['total']) if counts['total'] else 0}
        for value, label in Prisoner.Status.choices
    ]

    context = {
        'stats': stats,
        'events': events[:8],
        'status_breakdown': status_breakdown,
        'next_duties': DutySchedule.objects.filter(date__gte=today).order_by('date', 'start_time')[:5],
        'pending_complaints': Complaint.objects.filter(status=Complaint.Status.PENDING).count(),
        'today': today,
    }
    return render(request, 'dashboard.html', context)


def permission_denied(request, exception=None):
    """Friendly page for signed-in users who are not administrators."""
    return render(request, '403.html', status=403)
