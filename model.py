#!/usr/bin/env python3
"""
  model.py
  ========

  Description:           TODO
  Author:                Michael De Pasquale
  Creation Date:         2025-09-20
  Modification Date:     2025-09-22

"""

from datetime import datetime, timezone
import logging
from typing import Iterable

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy.ext.hybrid import hybrid_property


class JobDB:
    """Job database interface"""

    def __init__(self, path: str) -> None:
        self._engine = create_engine(path)
        self._log = logging.getLogger(__name__)
        ModelBase.metadata.create_all(self._engine)

    def _getNewIds(self, ids: Iterable[int]) -> set[int]:
        """Remove existing job IDs from ids, returning a set."""
        ids = set(ids)

        with Session(self._engine) as session:
            return ids - {
                job.jobId
                for job in session.scalars(
                    select(SeekJobModel).where(SeekJobModel.jobId.in_(ids))
                ).all()
            }

    def addNewJobs(
        self, candidates: Iterable["SeekJobModel"]
    ) -> Iterable["SeekJobModel"]:
        """Add new jobs from candidates, discarding those that have been seen. Yield new jobs."""
        candidates = list(candidates)
        newIds = self._getNewIds(c.jobId for c in candidates)

        # Featured jobs can show up twice
        alreadyAdded = set()

        with Session(self._engine) as session:
            for newJob in filter(
                lambda c: c.jobId in newIds and c.jobId not in alreadyAdded, candidates
            ):
                alreadyAdded.add(newJob.jobId)
                session.add(newJob)
                self._log.debug(f"Adding new job: {newJob}")

                yield newJob

            session.commit()

    def getAllJobs(self) -> list["SeekJobModel"]:
        """Retrieve all SeekJobModel instances"""
        with Session(self._engine) as session:
            return list(
                # pylint: disable=no-member
                session.scalars(select(SeekJobModel).order_by(SeekJobModel.seen.desc()))
            )


class ModelBase(DeclarativeBase):
    pass


class SeekJobModel(ModelBase):
    """Represents a job listing on seek.com.au"""

    __tablename__ = "seek_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    jobId: Mapped[int] = mapped_column(unique=True)
    name: Mapped[str] = mapped_column(nullable=False)
    desc: Mapped[str] = mapped_column(nullable=False)

    _seen: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # datetimes should be timezone-aware
    @hybrid_property
    def seen(self) -> datetime:
        return self._seen.replace(tzinfo=timezone.utc)

    @seen.setter
    def seen(self, val: datetime) -> None:
        self._seen = val

    # pylint: disable=no-self-argument
    @seen.expression
    def seen(cls) -> object:
        return cls._seen
