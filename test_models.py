
from app.database import engine, Base
from app import models

print("Registered tables:")

for table in Base.metadata.sorted_tables:
    print("-", table.name)

print("\nModel integration successful!")
