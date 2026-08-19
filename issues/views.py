"""API views built with Django REST Framework.

Records are plain Python objects from issues.models persisted to JSON files —
there is no ORM model here, so DRF is used for its request parsing, content
negotiation and Response rendering rather than for ModelSerializers.
"""
import json

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import ParseError
from rest_framework.response import Response

from issues.models import Reporter, Issue, CriticalIssue, LowPriorityIssue

DATA_DIR = settings.BASE_DIR / 'data'
REPORTERS_FILE = DATA_DIR / 'reporters.json'
ISSUES_FILE = DATA_DIR / 'issues.json'


def read_records(path):
    """Return the list of records in a JSON file, or [] if it does not exist."""
    if not path.exists():
        return []
    with open(path, 'r') as f:
        return json.load(f)


def write_records(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(records, f, indent=2)


def parse_body(request):
    """Return the request body as a dict.

    DRF parses JSON into request.data; a malformed body raises ParseError on
    access, which is converted here so every failure shares one error shape.
    """
    try:
        data = request.data
    except ParseError:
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


def error(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({'error': message}, status=code)


@api_view(['GET', 'POST'])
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
        return error(str(exc))

    records = read_records(REPORTERS_FILE)
    if any(record['id'] == reporter.id for record in records):
        return error(f'Reporter with id {reporter.id} already exists')

    records.append(reporter.to_dict())
    write_records(REPORTERS_FILE, records)
    return Response(reporter.to_dict(), status=status.HTTP_201_CREATED)


def get_reporters(request):
    records = read_records(REPORTERS_FILE)

    if request.query_params.get('id') is not None:
        try:
            reporter_id = parse_id(request.query_params.get('id'), 'id')
        except ValueError as exc:
            return error(str(exc))
        for record in records:
            if record['id'] == reporter_id:
                return Response(record, status=status.HTTP_200_OK)
        return error('Reporter not found', status.HTTP_404_NOT_FOUND)

    return Response(records, status=status.HTTP_200_OK)


@api_view(['GET', 'POST'])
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
        return error(str(exc))

    records = read_records(ISSUES_FILE)
    if any(record['id'] == issue.id for record in records):
        return error(f'Issue with id {issue.id} already exists')

    records.append(issue.to_dict())
    write_records(ISSUES_FILE, records)

    response_data = issue.to_dict()
    response_data['message'] = issue.describe()
    return Response(response_data, status=status.HTTP_201_CREATED)


def get_issues(request):
    records = read_records(ISSUES_FILE)

    if request.query_params.get('id') is not None:
        try:
            issue_id = parse_id(request.query_params.get('id'), 'id')
        except ValueError as exc:
            return error(str(exc))
        for record in records:
            if record['id'] == issue_id:
                return Response(record, status=status.HTTP_200_OK)
        return error('Issue not found', status.HTTP_404_NOT_FOUND)

    issue_status = request.query_params.get('status')
    if issue_status is not None:
        if issue_status not in Issue.ALLOWED_STATUSES:
            return error('Status must be one of: '
                         + ', '.join(Issue.ALLOWED_STATUSES))
        records = [r for r in records if r['status'] == issue_status]

    return Response(records, status=status.HTTP_200_OK)
