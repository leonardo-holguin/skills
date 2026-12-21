# Data

## Ownership

```python
class Order(Base):
    __tablename__ = "orders"
    __table_args__ = ({"schema": "orders"},)
    id: Mapped[int] = mapped_column(primary_key=True)
    # Cross-module: foreign key by name, never a relationship
    product_id: Mapped[int] = mapped_column(ForeignKey("catalog.products.id"))
    quantity: Mapped[int]
    # Copied at purchase time; later price changes do not apply
    total_cents: Mapped[int]
```

- Foreign key by name: referential integrity without importing the other module.
- All models share one `Base`; `main.py` imports every module, so all tables are registered before use. Alembic's `env.py` must import them too, with `include_schemas=True`.
- Never `ON DELETE CASCADE` across modules: deletion is a business operation of each owner.
- One migration history for the application, with each migration touching a single schema.

## Screens and reports that cross modules

| Need | Approach |
| --- | --- |
| One page with data from a few modules | Compose in the route or a dedicated read function: one batch call per module |
| Filter or sort by another module's data | Local copy of the needed columns, updated from events |
| Analytics across everything | Separate reporting views or warehouse, read-only, documented as an exception |

Composition belongs in a module that already depends on the others, or next to `main.py`; never in `shared/`.
