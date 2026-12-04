"""Ownership predicates shared by repositories.

``actor_id`` must come from a verified credential, never from a request payload.
Inaccessible and missing records look identical to callers (both return ``None``).
"""

import uuid

from sqlalchemy import ColumnElement, and_

from app.models import Project


def owned_by(actor_id: uuid.UUID) -> ColumnElement[bool]:
    return and_(Project.owner_user_id == actor_id, Project.deleted_at.is_(None))
