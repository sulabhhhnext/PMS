from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from core.decorators import admin_required
from core.utils import paginate

from .forms import PrisonerForm
from .models import Prisoner


@admin_required
def prisoner_list(request):
    prisoners = Prisoner.objects.all()

    # --- search: every word must match the ID or the first/last name --------
    q = request.GET.get('q', '').strip()
    for word in q.split():
        prisoners = prisoners.filter(
            Q(prisoner_id__icontains=word) | Q(first_name__icontains=word) | Q(last_name__icontains=word)
        )

    # --- filters -------------------------------------------------------------
    gender = request.GET.get('gender', '')
    status = request.GET.get('status', '')
    offence = request.GET.get('offence', '')
    cell_block = request.GET.get('cell_block', '')
    if gender:
        prisoners = prisoners.filter(gender=gender)
    if status:
        prisoners = prisoners.filter(status=status)
    if offence:
        prisoners = prisoners.filter(offence=offence)
    if cell_block:
        prisoners = prisoners.filter(cell_block=cell_block)

    context = {
        'q': q,
        'gender': gender, 'status': status, 'offence': offence, 'cell_block': cell_block,
        'has_filters': any([gender, status, offence, cell_block]),
        'has_search': bool(q or gender or status or offence or cell_block),
        'gender_choices': Prisoner.Gender.choices,
        'status_choices': Prisoner.Status.choices,
        # Drop-down options come from the database, so they always match real data.
        'offences': Prisoner.objects.order_by('offence').values_list('offence', flat=True).distinct(),
        'cell_blocks': Prisoner.objects.order_by('cell_block').values_list('cell_block', flat=True).distinct(),
        **paginate(request, prisoners),
    }
    return render(request, 'prisoners/list.html', context)


@admin_required
def prisoner_detail(request, pk):
    prisoner = get_object_or_404(Prisoner, pk=pk)
    context = {
        'prisoner': prisoner,
        'visits': prisoner.visit_requests.all()[:5],
        'medical_requests': prisoner.medical_requests.all()[:5],
        'complaints': prisoner.complaints.all()[:5],
    }
    return render(request, 'prisoners/detail.html', context)


@admin_required
def prisoner_add(request):
    if request.method == 'POST':
        form = PrisonerForm(request.POST, request.FILES)
        if form.is_valid():
            prisoner = form.save()
            messages.success(request, f'{prisoner.full_name} ({prisoner.prisoner_id}) was added.')
            return redirect('prisoners:list')
    else:
        form = PrisonerForm()
    return render(request, 'prisoners/form.html', {'form': form, 'title': 'Add Prisoner'})


@admin_required
def prisoner_edit(request, pk):
    prisoner = get_object_or_404(Prisoner, pk=pk)
    if request.method == 'POST':
        form = PrisonerForm(request.POST, request.FILES, instance=prisoner)
        if form.is_valid():
            form.save()
            messages.success(request, f'{prisoner.full_name} was updated.')
            return redirect('prisoners:detail', pk=prisoner.pk)
    else:
        form = PrisonerForm(instance=prisoner)         # pre-fills every field
    return render(request, 'prisoners/form.html', {'form': form, 'prisoner': prisoner, 'title': 'Edit Prisoner'})


@admin_required
@require_http_methods(['GET', 'POST'])
def prisoner_delete(request, pk):
    prisoner = get_object_or_404(Prisoner, pk=pk)
    if request.method == 'POST':
        name = prisoner.full_name
        prisoner.delete()
        messages.success(request, f'{name} was deleted.')
        return redirect('prisoners:list')
    # GET: ask "Are you sure?" instead of deleting straight away.
    context = {
        'prisoner': prisoner,
        'visit_count': prisoner.visit_requests.count(),
        'medical_count': prisoner.medical_requests.count(),
        'complaint_count': prisoner.complaints.count(),
    }
    return render(request, 'prisoners/confirm_delete.html', context)
