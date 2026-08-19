"""OOP data model for DevTrack.

Plain Python classes (no Django ORM) — records are persisted as JSON files.
"""
from abc import ABC, abstractmethod
from datetime import datetime


class BaseEntity(ABC):
    """Abstract base every DevTrack entity inherits from."""

    @abstractmethod
    def validate(self):
        pass

    def to_dict(self):
        return {
            key: value
            for key, value in self.__dict__.items()
        }


class Reporter(BaseEntity):
    """A person who files issues. One Reporter can file many Issues."""

    def __init__(self, id, name, email, team):
        self.id = id
        self.name = name
        self.email = email
        self.team = team

    def validate(self):
        if not self.name:
            raise ValueError('Name cannot be empty')
        if not isinstance(self.email, str) or '@' not in self.email:
            raise ValueError('Invalid email')
        if not self.team:
            raise ValueError('Team cannot be empty')


class Issue(BaseEntity):
    """A bug report or task filed by a Reporter."""

    ALLOWED_STATUSES = ['open', 'in_progress', 'resolved', 'closed']
    ALLOWED_PRIORITIES = ['low', 'medium', 'high', 'critical']

    def __init__(self, id, title, description, status, priority, reporter_id,
                 created_at=None):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id
        self.created_at = created_at or str(datetime.now())

    def validate(self):
        if not self.title:
            raise ValueError('Title cannot be empty')
        if self.status not in self.ALLOWED_STATUSES:
            raise ValueError(
                'Status must be one of: ' + ', '.join(self.ALLOWED_STATUSES)
            )
        if self.priority not in self.ALLOWED_PRIORITIES:
            raise ValueError(
                'Priority must be one of: ' + ', '.join(self.ALLOWED_PRIORITIES)
            )

    def describe(self):
        return f"{self.title} [{self.priority}]"


class CriticalIssue(Issue):
    """Overrides describe() for priority == 'critical'."""

    def describe(self):
        return f"[URGENT] {self.title} — needs immediate attention"


class LowPriorityIssue(Issue):
    """Overrides describe() for priority == 'low'."""

    def describe(self):
        return f"{self.title} — low priority, handle when free"
