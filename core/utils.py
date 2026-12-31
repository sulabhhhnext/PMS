import re

from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

PER_PAGE = 10


ELLIPSIS = '…'


def page_numbers(current, total, ends=3, around=1):
    """
    Which page numbers to show, e.g. 1 2 3 … 8 9 10.
    Always shows the first and last few pages plus the pages around the current one.
    """
    keep = set(range(1, min(ends, total) + 1))
    keep |= set(range(max(total - ends + 1, 1), total + 1))
    keep |= set(range(max(current - around, 1), min(current + around, total) + 1))
    result, previous = [], 0
    for number in sorted(keep):
        if number - previous == 2:            # only one page hidden: just show it
            result.append(previous + 1)
        elif number - previous > 2:
            result.append(ELLIPSIS)
        result.append(number)
        previous = number
    return result


def paginate(request, queryset, per_page=PER_PAGE):
    """
    Split a queryset into pages using Django's built-in Paginator.

    Returns a dict that the `partials/_pagination.html` template understands:
      page_obj    - the current page (iterate over it to get the records)
      page_range  - page numbers to show, e.g. 1 2 3 … 8 9 10
      querystring - the current search/filter parameters, so they survive page changes
    """
    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)
    return {
        'page_obj': page_obj,
        'page_range': page_numbers(page_obj.number, paginator.num_pages),
        'ellipsis': ELLIPSIS,
        'querystring': params.urlencode(),
    }


def next_code(model, field, prefix, width=3):
    """
    Work out the next free code such as P007 or C012.
    Looks at the existing codes, takes the highest number and adds one.
    """
    pattern = re.compile(rf'^{re.escape(prefix)}(\d+)$')
    highest = 0
    for value in model.objects.values_list(field, flat=True):
        match = pattern.match(value or '')
        if match:
            highest = max(highest, int(match.group(1)))
    return f'{prefix}{highest + 1:0{width}d}'


def status_tabs(queryset, choices, current):
    """
    Build the "All / Pending / Approved …" filter pills with a count on each.
    `queryset` should NOT already be filtered by status.
    """
    counts = {row['status']: row['n'] for row in queryset.order_by().values('status').annotate(n=Count('id'))}
    tabs = [{'value': '', 'label': 'All', 'count': sum(counts.values()), 'active': not current}]
    for value, label in choices:
        tabs.append({'value': value, 'label': label, 'count': counts.get(value, 0), 'active': current == value})
    return tabs


def redirect_back(request, default):
    """
    After a quick action (approve, reject …) go back to the page the admin
    was on, keeping the search/page. Only same-site addresses are allowed.
    """
    target = request.POST.get('next', '')
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect(default)
