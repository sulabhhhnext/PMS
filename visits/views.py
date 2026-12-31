from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import admin_required
from core.utils import paginate, redirect_back, status_tabs

from .forms import VisitRequestForm
from .models import VisitRequest


@admin_required
def visit_list(request):
    visits = VisitRequest.objects.select_related('prisoner')

    q = request.GET.get('q', '').strip()
    for word in q.split():
        visits = visits.filter(
            Q(visitor_name__icontains=word) | Q(prisoner__prisoner_id__icontains=word)
            | Q(prisoner__first_name__icontains=word) | Q(prisoner__last_name__icontains=word)
        )
    tabs = status_tabs(visits, VisitRequest.Status.choices, request.GET.get('status', ''))

    status = request.GET.get('status', '')
    if status:
        visits = visits.filter(status=status)

    context = {'q': q, 'status': status, 'tabs': tabs, **paginate(request, visits)}
    return render(request, 'visits/list.html', context)


@admin_required
def visit_add(request):
    form = VisitRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Visit request saved.')
        return redirect('visits:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Add Visit Request', 'back_url': 'visits:list', 'nav': 'visits'})


@admin_required
def visit_edit(request, pk):
    visit = get_object_or_404(VisitRequest, pk=pk)
    form = VisitRequestForm(request.POST or None, instance=visit)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Visit request updated.')
        return redirect('visits:list')
    return render(request, 'form_page.html', {
        'form': form, 'title': 'Edit Visit Request', 'back_url': 'visits:list', 'nav': 'visits'})


@admin_required
@require_POST
def visit_set_status(request, pk, status):
    """Approve / reject / complete with one click. Only POST is accepted."""
    visit = get_object_or_404(VisitRequest, pk=pk)
    if status not in VisitRequest.Status.values:
        messages.error(request, 'Unknown status.')
    else:
        visit.status = status
        visit.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Visit by {visit.visitor_name} marked as {visit.get_status_display().lower()}.')
    return redirect_back(request, 'visits:list')


@admin_required
@require_POST
def visit_delete(request, pk):
    visit = get_object_or_404(VisitRequest, pk=pk)
    visit.delete()
    messages.success(request, 'Visit request deleted.')
    return redirect_back(request, 'visits:list')
