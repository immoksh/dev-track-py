"""Function-based views backed by JSON file storage."""
import json

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from issues.models import Reporter, Issue, CriticalIssue, LowPriorityIssue

REPORTERS_FILE = settings.BASE_DIR / 'reporters.json'
ISSUES_FILE = settings.BASE_DIR / 'issues.json'


def read_records(path):
    """Return the list of records in a JSON file, or [] if it does not exist."""
    if not path.exists():
        return []
    with open(path, 'r') as f:
        return json.load(f)


def write_records(path, records):
    with open(path, 'w') as f:
        json.dump(records, f, indent=2)


def parse_body(request):
    """Parse the JSON request body, raising ValueError if it is malformed."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        raise ValueError('Request body must be valid JSON')
    if not isinstance(data, dict):
        raise ValueError('Request body must be a JSON object')
    return data


def require_fields(data, fields):
    """Raise ValueError naming the first missing field."""
    for field in fields:
        if field not in data:
            raise ValueError(f'{field} is required')


def parse_id(raw, label):
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValueError(f'{label} must be an integer')


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def reporters(request):
    if request.method == 'POST':
        return create_reporter(request)
    return get_reporters(request)


def create_reporter(request):
    try:
        data = parse_body(request)
        require_fields(data, ['id', 'name', 'email', 'team'])
        reporter = Reporter(
            id=parse_id(data['id'], 'id'),
            name=data['name'],
            email=data['email'],
            team=data['team'],
        )
        reporter.validate()
    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=400)

    records = read_records(REPORTERS_FILE)
    if any(record['id'] == reporter.id for record in records):
        return JsonResponse(
            {'error': f'Reporter with id {reporter.id} already exists'},
            status=400,
        )

    records.append(reporter.to_dict())
    write_records(REPORTERS_FILE, records)
    return JsonResponse(reporter.to_dict(), status=201)


def get_reporters(request):
    records = read_records(REPORTERS_FILE)

    if request.GET.get('id') is not None:
        try:
            reporter_id = parse_id(request.GET.get('id'), 'id')
        except ValueError as exc:
            return JsonResponse({'error': str(exc)}, status=400)
        for record in records:
            if record['id'] == reporter_id:
                return JsonResponse(record, status=200)
        return JsonResponse({'error': 'Reporter not found'}, status=404)

    return JsonResponse(records, safe=False, status=200)


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def issues(request):
    if request.method == 'POST':
        return create_issue(request)
    return get_issues(request)


def create_issue(request):
    try:
        data = parse_body(request)
        require_fields(
            data,
            ['id', 'title', 'description', 'status', 'priority', 'reporter_id'],
        )
        fields = dict(
            id=parse_id(data['id'], 'id'),
            title=data['title'],
            description=data['description'],
            status=data['status'],
            priority=data['priority'],
            reporter_id=parse_id(data['reporter_id'], 'reporter_id'),
        )
        # Pick the subclass whose describe() matches the priority.
        if data['priority'] == 'critical':
            issue = CriticalIssue(**fields)
        elif data['priority'] == 'low':
            issue = LowPriorityIssue(**fields)
        else:
            issue = Issue(**fields)
        issue.validate()
    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=400)

    records = read_records(ISSUES_FILE)
    if any(record['id'] == issue.id for record in records):
        return JsonResponse(
            {'error': f'Issue with id {issue.id} already exists'},
            status=400,
        )

    records.append(issue.to_dict())
    write_records(ISSUES_FILE, records)

    response_data = issue.to_dict()
    response_data['message'] = issue.describe()
    return JsonResponse(response_data, status=201)


def get_issues(request):
    records = read_records(ISSUES_FILE)

    if request.GET.get('id') is not None:
        try:
            issue_id = parse_id(request.GET.get('id'), 'id')
        except ValueError as exc:
            return JsonResponse({'error': str(exc)}, status=400)
        for record in records:
            if record['id'] == issue_id:
                return JsonResponse(record, status=200)
        return JsonResponse({'error': 'Issue not found'}, status=404)

    status = request.GET.get('status')
    if status is not None:
        if status not in Issue.ALLOWED_STATUSES:
            return JsonResponse(
                {'error': 'Status must be one of: '
                          + ', '.join(Issue.ALLOWED_STATUSES)},
                status=400,
            )
        records = [record for record in records if record['status'] == status]

    return JsonResponse(records, safe=False, status=200)
