"""
Base repository class for common database operations.
"""
from typing import TypeVar, Type, List, Optional, Generic
from sqlalchemy.orm import Session
from sqlalchemy import select, update, delete, func
from config.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Base repository with common CRUD operations.
    """

    def __init__(self, model: Type[ModelType], session: Session):
        self.model = model
        self.session = session

    def get_by_id(self, id: int) -> Optional[ModelType]:
        """
        Get a single record by ID.
        """
        return self.session.query(self.model).filter(self.model.__table__.columns[0] == id).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        """
        Get all records with pagination.
        """
        return self.session.query(self.model).offset(skip).limit(limit).all()

    def create(self, obj: ModelType) -> ModelType:
        """
        Create a new record.
        """
        self.session.add(obj)
        self.session.commit()
        self.session.refresh(obj)
        return obj

    def update(self, obj: ModelType) -> ModelType:
        """
        Update an existing record.
        """
        self.session.commit()
        self.session.refresh(obj)
        return obj

    def delete(self, id: int) -> bool:
        """
        Delete a record by ID.
        """
        obj = self.get_by_id(id)
        if obj:
            self.session.delete(obj)
            self.session.commit()
            return True
        return False

    def count(self) -> int:
        """
        Count all records.
        """
        return self.session.query(func.count(self.model.__table__.columns[0])).scalar()

    def exists(self, id: int) -> bool:
        """
        Check if a record exists by ID.
        """
        return self.get_by_id(id) is not None

    def filter_by(self, **kwargs) -> List[ModelType]:
        """
        Filter records by keyword arguments.
        """
        return self.session.query(self.model).filter_by(**kwargs).all()

    def get_one_by(self, **kwargs) -> Optional[ModelType]:
        """
        Get a single record by keyword arguments.
        """
        return self.session.query(self.model).filter_by(**kwargs).first()

    def bulk_create(self, objects: List[ModelType]) -> List[ModelType]:
        """
        Create multiple records in bulk.
        """
        self.session.add_all(objects)
        self.session.commit()
        for obj in objects:
            self.session.refresh(obj)
        return objects
