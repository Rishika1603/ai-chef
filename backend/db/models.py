from datetime import datetime

from sqlalchemy import CheckConstraint, Column, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Recipe(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)

    def __str__(self):
        return self.name


class Ingredient(Base):
    __tablename__ = "ingredients"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)


class PantryItem(Base):
    """One pantry item and how many we have (one row per item name)."""
    __tablename__ = "pantry_items"
    __table_args__ = (CheckConstraint("quantity >= 0", name="ck_pantry_quantity_not_negative"),)
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    quantity = Column(Integer, nullable=False, default=1)


class Plan(Base):
    """A generated meal plan (persisted for history)."""
    __tablename__ = "plans"
    id = Column(Integer, primary_key=True)
    diet = Column(String, nullable=False)
    days = Column(Integer, nullable=False)
    model = Column(String, nullable=False, default="rule-based")
    meals = Column(Text, nullable=False)  # JSON payload
    created_at = Column(DateTime, default=datetime.utcnow)


class Order(Base):
    """A (mock) grocery order placed by the Shopper agent."""
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    order_id = Column(String, nullable=True)
    status = Column(String, nullable=False)
    ingredients = Column(Text, nullable=False)  # JSON array
    created_at = Column(DateTime, default=datetime.utcnow)
