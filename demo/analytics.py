from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Avg, Count, Min, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Course, CourseEnrollment, Expense, LearningActivity, Lesson, LessonProgress, team_member_q, InstructorRequest, CourseRevenue, Instructor, CourseEvaluation

PRESETS = {'7': 'Last 7 days', '30': 'Last 30 days', '90': 'Last 90 days', '365': 'Last 12 months', 'all': 'All time'}
DEFAULT_PRESET = '30'


def _students():
    """Real customers only: admin, developer and staff accounts never count toward analytics"""
    return User.objects.exclude(team_member_q())


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _resolve_range(params, today):
    """
    Work out the selected date range from the query string.
    Returns (preset_key or 'custom', start_date, end_date) with both dates inclusive.
    """
    start, end = _parse_date(params.get('start')), _parse_date(params.get('end'))
    if start or end:
        end = min(end or today, today)
        start = start or end - timedelta(days=29)
        if start > end:
            start, end = end, start
        return 'custom', start, end

    preset = params.get('period', DEFAULT_PRESET)
    preset = preset if preset in PRESETS else DEFAULT_PRESET
    if preset == 'all':
        first = User.objects.aggregate(d=Min('date_joined'))['d']
        start = timezone.localtime(first).date() if first else today
        return preset, min(start, today), today
    return preset, today - timedelta(days=int(preset) - 1), today


def _aware(d):
    """Start of the given local day as an aware datetime"""
    return timezone.make_aware(datetime.combine(d, time.min))


def _buckets(start, end):
    """
    Pick a chart granularity that keeps the number of points readable.
    Returns (bucket_dates, key_function, label_format, granularity_name).
    """
    days = (end - start).days + 1
    if days <= 62:
        return [start + timedelta(days=i) for i in range(days)], (lambda d: d), '%b %d', 'day'
    if days <= 210:
        first = start - timedelta(days=start.weekday())
        buckets = [first + timedelta(weeks=i) for i in range((end - first).days // 7 + 1)]
        return buckets, (lambda d: d - timedelta(days=d.weekday())), '%b %d', 'week'
    buckets, d = [], start.replace(day=1)
    while d <= end:
        buckets.append(d)
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return buckets, (lambda d: d.replace(day=1)), '%b %Y', 'month'


def _series(queryset, date_field, buckets, key, value_field=None):
    """Count (or sum value_field) per bucket; missing buckets are 0"""
    data = defaultdict(float)
    for d, v in queryset.values_list(date_field, value_field or 'id'):
        if d is None:
            continue
        if hasattr(d, 'hour'):
            d = timezone.localtime(d).date()
        data[key(d)] += float(v or 0) if value_field else 1
    return [data.get(b, 0) for b in buckets]


def _pct(part, whole):
    return round(part * 100 / whole) if whole else 0


def _change(current, previous):
    if not previous:
        return None
    return round((float(current) - float(previous)) * 100 / float(previous))


def _revenue(qs):
    return qs.aggregate(total=Sum('course__price'))['total'] or Decimal('0')


@login_required
def analytics_dashboard(request):
    """
    Business analytics for the site owner (superusers only).
    Every number on the page respects the selected date range and course filter.
    """
    if not request.user.is_superuser:
        messages.error(request, 'You do not have permission to view analytics.')
        return redirect('dashboard')

    today = timezone.localdate()
    now = timezone.now()
    preset, start_date, end_date = _resolve_range(request.GET, today)
    range_days = (end_date - start_date).days + 1
    start, end = _aware(start_date), _aware(end_date + timedelta(days=1))  # [start, end)
    prev_start, prev_end = start - timedelta(days=range_days), start

    all_courses = list(Course.objects.order_by('title'))
    try:
        selected_course = next((c for c in all_courses if c.id == int(request.GET.get('course', ''))), None)
    except ValueError:
        selected_course = None

    # ---- Base querysets (course filter applied everywhere) ----
    # Team accounts (admin, developer, staff) are excluded here, so none of their purchases,
    # lesson views, completions or activity reach any number on this page.
    paid = (CourseEnrollment.objects.exclude(payment_method='admin_access').exclude(payment_method='instructor_access')
            .exclude(team_member_q('user__')).select_related('course'))
    progress = LessonProgress.objects.exclude(team_member_q('user__'))
    lessons_qs = Lesson.objects.all()
    if selected_course:
        paid = paid.filter(course=selected_course)
        progress = progress.filter(lesson__module__course=selected_course)
        lessons_qs = lessons_qs.filter(module__course=selected_course)
    students = _students()
    course_students = students.filter(enrollments__in=paid.filter(status='approved')).distinct() if selected_course else students

    # ---- Course evaluations ----
    evaluations = CourseEvaluation.objects.filter(submitted_at__gte=start, submitted_at__lt=end)
    if selected_course:
        evaluations = evaluations.filter(course=selected_course)
    total_evaluations = evaluations.count()
    avg_content_clarity = evaluations.aggregate(avg=Avg('material_clarity'))['avg'] or 0
    avg_instructor_effectiveness = evaluations.aggregate(avg=Avg('instructor_effectiveness'))['avg'] or 0
    avg_video_quality = evaluations.aggregate(avg=Avg('video_audio_quality'))['avg'] or 0
    avg_recommend = evaluations.aggregate(avg=Avg('recommend_rating'))['avg'] or 0

    # ---- Instructor analytics ----
    instructor_requests = InstructorRequest.objects.all()
    active_instructors = Instructor.objects.filter(is_approved=True, is_independent=True)
    if selected_course:
        instructor_requests = instructor_requests.filter()
        active_instructors = active_instructors.filter(courses__in=[selected_course])
    total_instructors = active_instructors.count()
    pending_instructor_requests = instructor_requests.filter(status='pending').count()
    approved_instructor_requests = instructor_requests.filter(status='approved').count()
    rejected_instructor_requests = instructor_requests.filter(status='rejected').count()

    # Instructor earnings calculation
    instructor_earnings = CourseRevenue.objects.filter(course__in=Course.objects.all())
    if selected_course:
        instructor_earnings = instructor_earnings.filter(course=selected_course)
    total_instructor_share = instructor_earnings.aggregate(total=Sum('instructor_share'))['total'] or Decimal('0')
    total_platform_share = instructor_earnings.aggregate(total=Sum('platform_share'))['total'] or Decimal('0')

    approved = paid.filter(status='approved').annotate(rd=Coalesce('approved_at', 'created_at'))
    sales = approved.filter(rd__gte=start, rd__lt=end)
    prev_sales = approved.filter(rd__gte=prev_start, rd__lt=prev_end)
    requests_in_range = paid.filter(created_at__gte=start, created_at__lt=end)
    decided_in_range = requests_in_range.filter(status__in=['approved', 'rejected'])
    pending_now = paid.filter(status='pending')

    period_revenue, prev_revenue = _revenue(sales), _revenue(prev_sales)
    new_students = students.filter(date_joined__gte=start, date_joined__lt=end)
    prev_new_students = students.filter(date_joined__gte=prev_start, date_joined__lt=prev_end).count()
    if selected_course:
        # New students for a course = first-time buyers of that course in the range
        new_students_count = sales.values('user').distinct().count()
        prev_new_students = prev_sales.values('user').distinct().count()
    else:
        new_students_count = new_students.count()

    # Active learners: per-day activity log site-wide; lesson views/completions for a single course
    if selected_course:
        active_users = progress.filter(
            Q(last_viewed_at__gte=start, last_viewed_at__lt=end) | Q(completed_at__gte=start, completed_at__lt=end)
        ).filter(user__in=students).values('user').distinct()
    else:
        active_users = LearningActivity.objects.filter(
            user__in=students, date__gte=start_date, date__lte=end_date
        ).values('user').distinct()
    active_learners = active_users.count()
    lessons_completed = progress.filter(user__in=students, completed=True, completed_at__gte=start, completed_at__lt=end).count()

    # ---- Course performance ----
    courses = [c for c in all_courses if not selected_course or c.id == selected_course.id]
    lesson_counts = dict(
        Lesson.objects.values('module__course_id').annotate(n=Count('id')).values_list('module__course_id', 'n')
    )
    evaluation_counts = dict(
        CourseEvaluation.objects.values('course_id').annotate(n=Count('id')).values_list('course_id', 'n')
    )
    range_stats = {
        r['course_id']: r for r in paid.values('course_id').annotate(
            range_requests=Count('id', filter=Q(created_at__gte=start, created_at__lt=end)),
            total_students=Count('id', filter=Q(status='approved')),
            pending_count=Count('id', filter=Q(status='pending')),
        )
    }
    range_sales_stats = {
        r['course_id']: r for r in sales.values('course_id').annotate(n=Count('id'), total=Sum('course__price'))
    }
    enrolled_pairs = set(paid.filter(status='approved').values_list('user_id', 'course_id'))
    completed_counts, started_pairs = {}, set()
    for row in progress.values('user_id', 'lesson__module__course_id').annotate(done=Count('id', filter=Q(completed=True))):
        pair = (row['user_id'], row['lesson__module__course_id'])
        if pair in enrolled_pairs:
            started_pairs.add(pair)
            completed_counts[pair] = row['done']

    course_rows = []
    for c in courses:
        s = range_stats.get(c.id, {})
        lesson_count = lesson_counts.get(c.id, 0)
        pairs = [p for p in enrolled_pairs if p[1] == c.id]
        course_rows.append({
            'course': c,
            'lesson_count': lesson_count,
            'range_sales': range_sales_stats.get(c.id, {}).get('n', 0),
            'range_requests': s.get('range_requests', 0),
            'range_revenue': range_sales_stats.get(c.id, {}).get('total') or Decimal('0'),
            'total_students': s.get('total_students', 0),
            'pending': s.get('pending_count', 0),
            'avg_completion': round(sum(_pct(completed_counts.get(p, 0), lesson_count) for p in pairs) / len(pairs)) if pairs and lesson_count else 0,
            'finished': sum(1 for p in pairs if lesson_count and completed_counts.get(p, 0) >= lesson_count),
            'not_started': sum(1 for p in pairs if p not in started_pairs),
            'evaluation_count': evaluation_counts.get(c.id, 0),
        })
    course_rows.sort(key=lambda r: (r['range_revenue'], r['range_sales'], r['total_students']), reverse=True)
    enrolled_total = sum(r['total_students'] for r in course_rows)
    avg_completion = round(sum(r['avg_completion'] * r['total_students'] for r in course_rows) / enrolled_total) if enrolled_total else 0

    # ---- Lessons engaged with in the range ----
    in_range = Q(progress__last_viewed_at__gte=start, progress__last_viewed_at__lt=end) | Q(progress__completed_at__gte=start, progress__completed_at__lt=end)
    lesson_rows = [
        {'lesson': l, 'views': l.views, 'completions': l.completions, 'rate': _pct(l.completions, l.views)}
        for l in lessons_qs.select_related('module__course').annotate(
            views=Count('progress', filter=in_range & Q(progress__user__in=students), distinct=True),
            completions=Count('progress', filter=Q(progress__completed=True, progress__completed_at__gte=start,
                                                   progress__completed_at__lt=end, progress__user__in=students), distinct=True),
        ).filter(views__gt=0).order_by('-views', '-completions')[:10]
    ]

    # ---- Time series ----
    buckets, key, fmt, granularity = _buckets(start_date, end_date)
    if selected_course:
        activity_qs = progress.filter(user__in=students, last_viewed_at__gte=start, last_viewed_at__lt=end)
        activity_series = _series(activity_qs, 'last_viewed_at', buckets, key)
    else:
        activity_series = _series(LearningActivity.objects.filter(user__in=students, date__gte=start_date, date__lte=end_date), 'date', buckets, key)
    chart_data = {
        'granularity': granularity,
        'labels': [b.strftime(fmt) for b in buckets],
        'revenue': _series(sales, 'rd', buckets, key, 'course__price'),
        'sales': _series(sales, 'rd', buckets, key),
        'requests': _series(requests_in_range, 'created_at', buckets, key),
        # For one course, "new students" are its buyers (a user can buy a course only once)
        'signups': _series(sales, 'rd', buckets, key) if selected_course else _series(new_students, 'date_joined', buckets, key),
        'activity': activity_series,
        'completions': _series(progress.filter(user__in=students, completed=True, completed_at__gte=start, completed_at__lt=end), 'completed_at', buckets, key),
    }

    # ---- Breakdowns (all within the range) ----
    status_counts = dict(requests_in_range.values_list('status').annotate(n=Count('id')))
    payment_counts = list(sales.values('payment_method').annotate(n=Count('id')).order_by('-n'))
    city_counts = list(sales.exclude(city__isnull=True).exclude(city='').values('city').annotate(n=Count('id')).order_by('-n')[:8])
    instructor_status_counts = dict(instructor_requests.values_list('status').annotate(n=Count('id')))
    chart_data.update({
        'status': {'labels': ['Approved', 'Pending', 'Rejected'],
                   'values': [status_counts.get('approved', 0), status_counts.get('pending', 0), status_counts.get('rejected', 0)]},
        'payment': {'labels': [p['payment_method'].replace('_', ' ').title() for p in payment_counts], 'values': [p['n'] for p in payment_counts]},
        'course_revenue': {'labels': [r['course'].title for r in course_rows], 'values': [float(r['range_revenue']) for r in course_rows]},
        'course_completion': {'labels': [r['course'].title for r in course_rows], 'values': [r['avg_completion'] for r in course_rows]},
        'cities': {'labels': [c['city'] for c in city_counts], 'values': [c['n'] for c in city_counts]},
        'instructor_status': {'labels': ['Approved', 'Pending', 'Rejected'],
                             'values': [instructor_status_counts.get('approved', 0), instructor_status_counts.get('pending', 0), instructor_status_counts.get('rejected', 0)]},
    })

    # ---- Insights ----
    range_label = PRESETS.get(preset) if preset != 'custom' else f"{start_date:%b %d, %Y} – {end_date:%b %d, %Y}"
    insights = []
    if pending_now.exists():
        oldest = pending_now.order_by('created_at').first()
        insights.append(('warning', f'{pending_now.count()} payment request(s) worth ${_revenue(pending_now)} are waiting for approval right now. '
                                    f'The oldest has been waiting {(now - oldest.created_at).days} day(s).'))
    if pending_instructor_requests:
        insights.append(('info', f'{pending_instructor_requests} instructor request(s) are pending review. Review them to approve new instructors.'))
    if total_evaluations > 0:
        if avg_recommend >= 8:
            insights.append(('success', f'Students are highly satisfied with courses, giving an average recommendation rating of {avg_recommend}/10.'))
        elif avg_recommend <= 5:
            insights.append(('warning', f'Students are moderately satisfied with courses, average recommendation rating is {avg_recommend}/10. Consider reviewing course quality.'))
    revenue_change = _change(period_revenue, prev_revenue)
    if revenue_change is not None:
        if revenue_change <= -20:
            insights.append(('warning', f'Revenue is down {abs(revenue_change)}% compared with the previous {range_days} days.'))
        elif revenue_change >= 20:
            insights.append(('success', f'Revenue is up {revenue_change}% compared with the previous {range_days} days.'))
    if total_instructors > 0:
        insights.append(('success', f'You have {total_instructors} active independent instructors contributing to the platform.'))
    for r in course_rows:
        if r['course'].is_published and r['range_sales'] == 0:
            insights.append(('info', f'"{r["course"].title}" had no sales in this period. Consider promoting it or reviewing its price.'))
        if r['total_students'] >= 3 and r['avg_completion'] < 30:
            insights.append(('warning', f'Students of "{r["course"].title}" complete only {r["avg_completion"]}% on average. Check whether lessons are too long or difficult.'))
        if r['lesson_count'] == 0:
            insights.append(('warning', f'"{r["course"].title}" has no lessons yet.'))
    not_started_total = sum(r['not_started'] for r in course_rows)
    if not_started_total:
        insights.append(('info', f'{not_started_total} paid enrollment(s) have not started learning yet. A reminder message could help.'))
    top = course_rows[0] if course_rows else None
    if top and top['range_revenue'] > 0 and not selected_course:
        insights.append(('success', f'Top earner in this period: "{top["course"].title}" with ${top["range_revenue"]} from {top["range_sales"]} sale(s).'))
    if decided_in_range.exists() and status_counts.get('rejected'):
        insights.append(('info', f'{_pct(status_counts["rejected"], decided_in_range.count())}% of payments reviewed in this period were rejected. Clear payment instructions can reduce this.'))
    if not sales.exists() and not requests_in_range.exists() and not active_learners:
        insights.append(('info', 'No sales, requests or learning activity in this period. Try a wider date range.'))

    filter_query = request.GET.urlencode()
    context = {
        'presets': PRESETS,
        'preset': preset,
        'start_date': start_date,
        'end_date': end_date,
        'today': today,
        'range_label': range_label,
        'range_days': range_days,
        'courses': all_courses,
        'selected_course': selected_course,
        'filter_query': filter_query,
        'kpis': {
            'period_revenue': period_revenue,
            'revenue_change': revenue_change,
            'period_sales': sales.count(),
            'sales_change': _change(sales.count(), prev_sales.count()),
            'requests': requests_in_range.count(),
            'approval_rate': _pct(status_counts.get('approved', 0), decided_in_range.count()),
            'pending_count': pending_now.count(),
            'pending_value': _revenue(pending_now),
            'total_students': course_students.count(),
            'new_students': new_students_count,
            'students_change': _change(new_students_count, prev_new_students),
            'active_learners': active_learners,
            'lessons_completed': lessons_completed,
            'avg_completion': avg_completion,
            'finished_total': sum(r['finished'] for r in course_rows),
            'enrolled_total': enrolled_total,
            'avg_order': (period_revenue / sales.count()).quantize(Decimal('0.01')) if sales.exists() else Decimal('0'),
            'total_instructors': total_instructors,
            'pending_instructor_requests': pending_instructor_requests,
            'approved_instructor_requests': approved_instructor_requests,
            'rejected_instructor_requests': rejected_instructor_requests,
            'total_instructor_share': total_instructor_share,
            'total_platform_share': total_platform_share,
            'total_evaluations': total_evaluations,
            'avg_content_clarity': round(avg_content_clarity, 1),
            'avg_instructor_effectiveness': round(avg_instructor_effectiveness, 1),
            'avg_video_quality': round(avg_video_quality, 1),
            'avg_recommend': round(avg_recommend, 1),
        },
        'course_rows': course_rows,
        'lesson_rows': lesson_rows,
        'insights': insights,
        'pending_list': pending_now.select_related('user').order_by('created_at')[:8],
        'recent_buyers': sales.select_related('user').order_by('-rd')[:6],
        'chart_data': chart_data,
    }
    return render(request, 'demo/analytics.html', context)


@login_required
def course_evaluation_details(request, course_id):
    """
    Detailed course evaluation breakdown for a specific course (admin only)
    """
    if not request.user.is_superuser:
        messages.error(request, 'You do not have permission to view evaluation details.')
        return redirect('dashboard')

    course = get_object_or_404(Course, id=course_id)
    evaluations = CourseEvaluation.objects.filter(course=course).select_related('user').order_by('-submitted_at')

    # Calculate averages
    avg_content_clarity = evaluations.aggregate(avg=Avg('material_clarity'))['avg'] or 0
    avg_goals_achieved = evaluations.aggregate(avg=Avg('learning_goals_achieved'))['avg'] or 0
    avg_instructor_effectiveness = evaluations.aggregate(avg=Avg('instructor_effectiveness'))['avg'] or 0
    avg_video_quality = evaluations.aggregate(avg=Avg('video_audio_quality'))['avg'] or 0
    avg_pricing_value = evaluations.aggregate(avg=Avg('pricing_value'))['avg'] or 0
    avg_platform_experience = evaluations.aggregate(avg=Avg('platform_experience'))['avg'] or 0
    avg_recommend = evaluations.aggregate(avg=Avg('recommend_rating'))['avg'] or 0

    # Rating distribution for recommendation (1-10)
    recommend_distribution = {}
    for i in range(1, 11):
        recommend_distribution[i] = evaluations.filter(recommend_rating=i).count()

    context = {
        'course': course,
        'evaluations': evaluations,
        'total_evaluations': evaluations.count(),
        'avg_content_clarity': round(avg_content_clarity, 1),
        'avg_goals_achieved': round(avg_goals_achieved, 1),
        'avg_instructor_effectiveness': round(avg_instructor_effectiveness, 1),
        'avg_video_quality': round(avg_video_quality, 1),
        'avg_pricing_value': round(avg_pricing_value, 1),
        'avg_platform_experience': round(avg_platform_experience, 1),
        'avg_recommend': round(avg_recommend, 1),
        'recommend_distribution': recommend_distribution,
    }
    return render(request, 'demo/course_evaluation_details.html', context)


@login_required
def income_statement(request):
    """
    Profit & loss report for the site owner (superusers only).
    Income = approved course sales in the period; expenses = daily Expense entries.
    Every number respects the selected date range and course filter
    (expenses are business-wide, so the course filter only narrows the income side).
    """
    if not request.user.is_superuser:
        messages.error(request, 'You do not have permission to view the income statement.')
        return redirect('dashboard')

    today = timezone.localdate()
    preset, start_date, end_date = _resolve_range(request.GET, today)
    range_days = (end_date - start_date).days + 1
    start, end = _aware(start_date), _aware(end_date + timedelta(days=1))  # [start, end)
    prev_start = start - timedelta(days=range_days)
    prev_start_date, prev_end_date = start_date - timedelta(days=range_days), start_date - timedelta(days=1)

    all_courses = list(Course.objects.order_by('title'))
    try:
        selected_course = next((c for c in all_courses if c.id == int(request.GET.get('course', ''))), None)
    except ValueError:
        selected_course = None

    # Income: approved enrollments, excluding team accounts and free admin/instructor access
    paid = (CourseEnrollment.objects.exclude(payment_method='admin_access').exclude(payment_method='instructor_access')
            .exclude(team_member_q('user__')).select_related('course'))
    if selected_course:
        paid = paid.filter(course=selected_course)
    approved = paid.filter(status='approved').annotate(rd=Coalesce('approved_at', 'created_at'))
    sales = approved.filter(rd__gte=start, rd__lt=end)
    prev_sales = approved.filter(rd__gte=prev_start, rd__lt=start)

    # Add instructor earnings to income statement
    instructor_earnings = CourseRevenue.objects.filter(course__in=Course.objects.all())
    if selected_course:
        instructor_earnings = instructor_earnings.filter(course=selected_course)
    total_instructor_share = instructor_earnings.aggregate(total=Sum('instructor_share'))['total'] or Decimal('0')
    total_platform_share = instructor_earnings.aggregate(total=Sum('platform_share'))['total'] or Decimal('0')

    # Expenses are recorded per day for the whole business (no course link)
    expenses_qs = Expense.objects.filter(date__gte=start_date, date__lte=end_date)
    prev_expenses_qs = Expense.objects.filter(date__gte=prev_start_date, date__lte=prev_end_date)

    revenue, prev_revenue = _revenue(sales), _revenue(prev_sales)
    expense_total = expenses_qs.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    prev_expense_total = prev_expenses_qs.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    net_profit = revenue - expense_total
    net_change_amount = net_profit - (prev_revenue - prev_expense_total)

    income_rows = list(
        sales.values('course_id', 'course__title')
        .annotate(n=Count('id'), total=Sum('course__price'))
        .order_by('-total', 'course__title')
    )
    for row in income_rows:
        row['share'] = _pct(row['total'], revenue)
    expense_rows = list(
        expenses_qs.values('name')
        .annotate(n=Count('id'), total=Sum('amount'))
        .order_by('-total', 'name')
    )
    for row in expense_rows:
        row['share'] = _pct(row['total'], expense_total)

    buckets, key, fmt, granularity = _buckets(start_date, end_date)
    revenue_series = _series(sales, 'rd', buckets, key, 'course__price')
    expense_series = _series(expenses_qs, 'date', buckets, key, 'amount')
    chart_data = {
        'granularity': granularity,
        'labels': [b.strftime(fmt) for b in buckets],
        'revenue': revenue_series,
        'expenses': expense_series,
        'net': [round(r - e, 2) for r, e in zip(revenue_series, expense_series)],
    }

    range_label = PRESETS.get(preset) if preset != 'custom' else f"{start_date:%b %d, %Y} – {end_date:%b %d, %Y}"
    context = {
        'presets': PRESETS,
        'preset': preset,
        'start_date': start_date,
        'end_date': end_date,
        'today': today,
        'range_label': range_label,
        'range_days': range_days,
        'courses': all_courses,
        'selected_course': selected_course,
        'revenue': revenue,
        'expense_total': expense_total,
        'net_profit': net_profit,
        'abs_net_profit': abs(net_profit),
        'abs_net_change': abs(net_change_amount),
        'net_change_amount': net_change_amount,
        'margin': _pct(net_profit, revenue) if revenue else None,
        'total_instructor_share': total_instructor_share,
        'total_platform_share': total_platform_share,
        'net_after_instructor_share': revenue - total_instructor_share - expense_total,
        'revenue_change': _change(revenue, prev_revenue),
        'expense_change': _change(expense_total, prev_expense_total),
        'sales_count': sales.count(),
        'expense_count': expenses_qs.count(),
        'income_rows': income_rows,
        'expense_rows': expense_rows,
        'recent_sales': sales.select_related('user').order_by('-rd')[:8],
        'expense_items': expenses_qs.select_related('created_by')[:10],
        'chart_data': chart_data,
    }
    return render(request, 'demo/income_statement.html', context)
