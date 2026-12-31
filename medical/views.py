from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import admin_required
from core.utils import paginate, redirect_back, status_tabs

from .forms import MedicalRequestForm
from .models import MedicalRequest


@admin_required
def medical_list(request):
    requests_qs = MedicalRequest.objects.select_related('prisoner')

    q = request.GET.get('q', '').strip()
    for word in q.split():
        requests_qs = requests_qs.filter(
            Q(medical_issue__icontains=word) | Q(assigned_staff__icontains=word)
            | Q(prisoner__prisoner_id__icontains=word) | Q(prisoner__first_name__icontains=word)
            | Q(prisoner__last_name__icontains=word)
        )
    tabs = status_tabs(requests_qs, MedicalRequest.Status.choices, request.GET.get('status', ''))

    status = request.GET.get('status', '')
    if status:
        requests_qs = requests_qs.filter(status=status)
    priority = request.GET.get('priority', '')
    if priority:
        requests_qs = requests_qs.filter(priority=priority)

    context = {
        'q': q, 'status': status, 'priority': priority, 'tabs': tabs,
        'priority_choices': MedicalRequest.Priority.choices,
        **paginate(request, requests_qs),
    }
    return render(request, 'medical/list.html', context)


@admin_required
def medical_add(request):
    form = MedicalRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Medical request saved.')
        return redirect('medical:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Add Medical Request', 'back_url': 'medical:list', 'nav': 'medical'})


@admin_required
def medical_edit(request, pk):
    item = get_object_or_404(MedicalRequest, pk=pk)
    form = MedicalRequestForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Medical request updated.')
        return redirect('medical:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Edit Medical Request', 'back_url': 'medical:list', 'nav': 'medical'})


@admin_required
@require_POST
def medical_set_status(request, pk, status):
    item = get_object_or_404(MedicalRequest, pk=pk)
    if status not in MedicalRequest.Status.values:
        messages.error(request, 'Unknown status.')
    else:
        item.status = status
        item.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Request for {item.prisoner.full_name} is now {item.get_status_display().lower()}.')
    return redirect_back(request, 'medical:list')


@admin_required
@require_POST
def medical_delete(request, pk):
    get_object_or_404(MedicalRequest, pk=pk).delete()
    messages.success(request, 'Medical request deleted.')
    return redirect_back(request, 'medical:list')
