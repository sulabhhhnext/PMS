from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import admin_required
from core.utils import paginate, redirect_back, status_tabs

from .forms import ComplaintForm, ComplaintResponseForm
from .models import Complaint


@admin_required
def complaint_list(request):
    complaints = Complaint.objects.select_related('prisoner')

    q = request.GET.get('q', '').strip()
    for word in q.split():
        complaints = complaints.filter(
            Q(complaint_id__icontains=word) | Q(description__icontains=word)
            | Q(prisoner__prisoner_id__icontains=word) | Q(prisoner__first_name__icontains=word)
            | Q(prisoner__last_name__icontains=word)
        )
    tabs = status_tabs(complaints, Complaint.Status.choices, request.GET.get('status', ''))

    status = request.GET.get('status', '')
    if status:
        complaints = complaints.filter(status=status)
    complaint_type = request.GET.get('type', '')
    if complaint_type:
        complaints = complaints.filter(complaint_type=complaint_type)

    context = {
        'q': q, 'status': status, 'type': complaint_type, 'tabs': tabs,
        'type_choices': Complaint.Type.choices,
        **paginate(request, complaints),
    }
    return render(request, 'complaints/list.html', context)


@admin_required
def complaint_detail(request, pk):
    """Shows the complaint and lets the administrator update its status and reply."""
    complaint = get_object_or_404(Complaint.objects.select_related('prisoner'), pk=pk)
    if request.method == 'POST':
        form = ComplaintResponseForm(request.POST, instance=complaint)
        if form.is_valid():
            form.save()
            messages.success(request, f'Complaint {complaint.complaint_id} updated.')
            return redirect('complaints:detail', pk=complaint.pk)
    else:
        form = ComplaintResponseForm(instance=complaint)
    return render(request, 'complaints/detail.html', {'complaint': complaint, 'form': form})


@admin_required
def complaint_add(request):
    form = ComplaintForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        complaint = form.save()
        messages.success(request, f'Complaint {complaint.complaint_id} recorded.')
        return redirect('complaints:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Add Complaint', 'back_url': 'complaints:list', 'nav': 'complaints'})


@admin_required
def complaint_edit(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    form = ComplaintForm(request.POST or None, instance=complaint)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Complaint {complaint.complaint_id} updated.')
        return redirect('complaints:detail', pk=complaint.pk)
    return render(request, 'form_page.html', {
        'form': form, 'title': f'Edit Complaint {complaint.complaint_id}',
        'back_url': 'complaints:list', 'nav': 'complaints'})


@admin_required
@require_POST
def complaint_delete(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    code = complaint.complaint_id
    complaint.delete()
    messages.success(request, f'Complaint {code} deleted.')
    return redirect_back(request, 'complaints:list')
