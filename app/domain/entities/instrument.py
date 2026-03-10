from dataclasses import dataclass


@dataclass(frozen=True)
class Instrument:
    symbol: str
    name: str | None
    market: str
    asset_type: str = "stock"
    active: bool = True


if __name__ == "__main__":
    item = Instrument(symbol="000001", name="平安银行", market="ab")
    print(item)
