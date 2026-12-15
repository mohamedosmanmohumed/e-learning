from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ExpenseForm
from .models import Expense, can_review_payments


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


@login_required
def expense_list(request):
    """
    Daily expenses: admins and staff can add. Staff see the entries they added and cannot change them;
    admins see everything and can edit or delete.
    """
    if not can_review_payments(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    is_admin = request.user.is_superuser

    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.created_by = request.user
            expense.save()
            messages.success(request, f'Expense "{expense.name}" (${expense.amount}) saved.')
            return redirect('expense_list')
    else:
        form = ExpenseForm(initial={'date': timezone.localdate()})

    today = timezone.localdate()
    start = _parse_date(request.GET.get('start')) or today.replace(day=1)
    end = _parse_date(request.GET.get('end')) or today
    if start > end:
        start, end = end, start

    expenses = Expense.objects.select_related('created_by', 'updated_by').filter(date__gte=start, date__lte=end)
    if not is_admin:
        expenses = expenses.filter(created_by=request.user)
    query = request.GET.get('q', '').strip()
    if query:
        expenses = expenses.filter(name__icontains=query)

    visible = Expense.objects.all() if is_admin else Expense.objects.filter(created_by=request.user)
    context = {
        'form': form,
        'expenses': expenses,
        'is_admin': is_admin,
        'start': start,
        'end': end,
        'query': query,
        'today': today,
        'range_total': expenses.aggregate(t=Sum('amount'))['t'] or 0,
        'today_total': visible.filter(date=today).aggregate(t=Sum('amount'))['t'] or 0,
        'month_total': visible.filter(date__gte=today.replace(day=1), date__lte=today).aggregate(t=Sum('amount'))['t'] or 0,
    }
    return render(request, 'demo/expenses.html', context)


@login_required
def expense_edit(request, expense_id):
    """Admins only: correct a saved expense"""
    if not request.user.is_superuser:
        messages.error(request, 'Only admins can edit saved expenses.')
        return redirect('expense_list')
    expense = get_object_or_404(Expense, pk=expense_id)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.updated_by = request.user
            expense.updated_at = timezone.now()
            expense.save()
            messages.success(request, f'Expense "{expense.name}" updated.')
            return redirect('expense_list')
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'demo/expense_edit.html', {'form': form, 'expense': expense})


@login_required
@require_POST
def expense_delete(request, expense_id):
    """Admins only: remove an expense entered by mistake"""
    if not request.user.is_superuser:
        messages.error(request, 'Only admins can delete expenses.')
        return redirect('expense_list')
    expense = get_object_or_404(Expense, pk=expense_id)
    name = expense.name
    expense.delete()
    messages.success(request, f'Expense "{name}" deleted.')
    return redirect('expense_list')
