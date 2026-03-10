from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


if __name__ == "__main__":
    print("Declarative base:", Base)
